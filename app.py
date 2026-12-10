import base64
import io
import json
import math
import os
import re
import zipfile
from datetime import datetime
from xml.sax.saxutils import escape

import ee
import folium
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
from pypdf import PdfReader
from scipy.ndimage import gaussian_filter, sobel
from shapely.geometry import LineString, Point, Polygon
from sklearn.cluster import KMeans
from streamlit_folium import st_folium
import streamlit as st

try:
    from google import genai as genai_client
except Exception:
    genai_client = None


# ==============================================================================
# 1. إعدادات الصفحة والأسرار والشعار
# ==============================================================================
st.set_page_config(
    page_title="عبر الجبال للتعدين | منصة الاستكشاف الذكي",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container {padding-top: 1rem; padding-bottom: 1.5rem; padding-left: 1.2rem; padding-right: 1.2rem;}
    h1, h2, h3 {color: #D4AF37;}
    .stButton>button {border-radius: 8px; font-weight: bold; border: 1px solid #D4AF37;}
    [data-testid="stMetricValue"] {font-size: 1.2rem !important; color: #D4AF37;}
    .company-banner {
        background: linear-gradient(90deg, rgba(212,175,55,0.14), rgba(212,175,55,0.04));
        border-right: 4px solid #D4AF37;
        padding: 10px 14px;
        border-radius: 8px;
        margin-bottom: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def get_secret(key: str, default=None):
    if key in os.environ and os.environ[key]:
        return os.environ[key]
    try:
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass
    return default


@st.cache_data
def get_logo_info():
    preferred = [
        "SAVE_٢٢١٣٣٩_٢٠٢٦٠٣١٨.jpg",
        "logo.png",
        "logo.jpg",
        "logo.jpeg",
    ]
    candidates = preferred + [
        f for f in os.listdir(".")
        if os.path.isfile(f) and f.lower().endswith((".png", ".jpg", ".jpeg")) and f not in preferred
    ]
    for fname in candidates:
        if os.path.exists(fname):
            with open(fname, "rb") as f:
                data = f.read()
            mime = "image/jpeg" if fname.lower().endswith((".jpg", ".jpeg")) else "image/png"
            return fname, mime, base64.b64encode(data).decode("utf-8"), data
    return None, "image/jpeg", None, None


LOGO_NAME, LOGO_MIME, LOGO_B64, LOGO_BYTES = get_logo_info()


def get_users_dict() -> dict:
    raw_json = get_secret("APP_USERS_JSON")
    if isinstance(raw_json, str) and raw_json.strip():
        try:
            parsed = json.loads(raw_json)
            if isinstance(parsed, dict) and parsed:
                return parsed
        except Exception:
            pass
    sec_users = get_secret("users")
    if isinstance(sec_users, dict) and sec_users:
        return sec_users
    return {"admin": "gold2026", "boss": "Abbar@2026"}


def check_password() -> bool:
    if st.session_state.get("authenticated", False):
        return True
    _, col_mid, _ = st.columns([1, 2, 1])
    with col_mid:
        if LOGO_B64:
            st.markdown(
                f"<div style='text-align:center; margin-bottom:8px;'><img src='data:{LOGO_MIME};base64,{LOGO_B64}' width='150' style='border-radius:10px;'></div>",
                unsafe_allow_html=True,
            )
        st.markdown(
            "<h3 style='text-align:center; color:#D4AF37;'>🔐 شركة عبر الجبال للتعدين وسبك ودمغ الذهب</h3>",
            unsafe_allow_html=True,
        )
        with st.form("login_form"):
            u = st.text_input("اسم المستخدم")
            p = st.text_input("كلمة المرور", type="password")
            if st.form_submit_button("دخول للنظام 🚀", use_container_width=True):
                users = get_users_dict()
                if u in users and str(users[u]) == p:
                    st.session_state["authenticated"] = True
                    st.session_state["current_user"] = u
                    st.rerun()
                else:
                    st.error("❌ بيانات الدخول غير صحيحة!")
    return False


if not check_password():
    st.stop()


# ==============================================================================
# 2. تهيئة Google Earth Engine
# ==============================================================================
def init_earth_engine(uploaded_json_bytes: bytes | None = None) -> tuple[bool, str]:
    key_dict = None
    if uploaded_json_bytes:
        try:
            key_dict = json.loads(uploaded_json_bytes.decode("utf-8"))
        except Exception as e:
            return False, f"ملف JSON غير صالح: {e}"
    else:
        raw_b64 = get_secret("EE_KEY_B64") or get_secret("ee_key_b64")
        if raw_b64:
            try:
                key_dict = json.loads(base64.b64decode(raw_b64).decode("utf-8"))
            except Exception as e:
                return False, f"تعذر فك تشفير EE_KEY_B64: {e}"

    if not key_dict:
        return False, "لم يتم العثور على مفتاح Google Earth Engine في الأسرار أو الرفع."

    try:
        credentials = ee.ServiceAccountCredentials(
            key_dict["client_email"], key_data=json.dumps(key_dict)
        )
        project_id = key_dict.get("project_id")
        if project_id:
            ee.Initialize(credentials, project=project_id)
        else:
            ee.Initialize(credentials)
        return True, f"متصل بـ Earth Engine ({key_dict.get('client_email', 'Service Account')})"
    except Exception as e:
        return False, f"فشل الاتصال بـ Earth Engine: {e}"


# ==============================================================================
# 3. قراءة البلوكات (PDF / KML / KMZ / إحداثيات) وحساب بياناتها
# ==============================================================================
def dms_to_dd(d, m, s):
    return float(d) + float(m) / 60.0 + float(s) / 3600.0


def clean_coord_text(text: str) -> str:
    t = text.replace("\n", " ")
    t = t.replace("’", "'").replace("‘", "'").replace("′", "'")
    t = t.replace("”", '"').replace("“", '"').replace("″", '"')
    t = re.sub(r"'{2,}", "'", t)
    t = re.sub(r'"{2,}', '"', t)
    return t


@st.cache_data(show_spinner=False)
def parse_blocks_from_pdf(pdf_bytes: bytes) -> dict:
    reader = PdfReader(io.BytesIO(pdf_bytes))
    raw_blocks = {}
    block_meta = {}

    block_code_re = re.compile(r"\b([A-Za-z]{2}\d{2})\b")
    coord_e_re = re.compile(r"(\d{1,3})\s*[°º]?\s*(\d{1,2})\s*[']?\s*([\d.]+)?\s*[\"”]?\s*E\b", re.IGNORECASE)
    coord_n_re = re.compile(r"(\d{1,3})\s*[°º]?\s*(\d{1,2})\s*[']?\s*([\d.]+)?\s*[\"”]?\s*N\b", re.IGNORECASE)

    current_block = None
    current_area_code = ""

    for page in reader.pages:
        lines = (page.extract_text() or "").splitlines()
        for line in lines:
            sline = clean_coord_text(line)
            m_blk = block_code_re.search(sline)
            if m_blk:
                current_block = m_blk.group(1).capitalize()
                parts = [p.strip() for p in sline.split("|") if p.strip()]
                if len(parts) >= 2 and parts[1].isdigit():
                    current_area_code = parts[1]
                block_meta.setdefault(current_block, {"code": current_area_code, "ore": "gold"})

            if not current_block:
                continue

            e_matches = list(coord_e_re.finditer(sline))
            n_matches = list(coord_n_re.finditer(sline))
            if e_matches and n_matches:
                em = e_matches[0]
                nm = n_matches[0]
                lon = dms_to_dd(em.group(1), em.group(2), em.group(3) or 0.0)
                lat_deg = float(nm.group(1))
                if lat_deg < 10:
                    lat_deg = 20.0 + lat_deg
                lat = dms_to_dd(lat_deg, nm.group(2), nm.group(3) or 0.0)

                if 21.0 <= lat <= 32.0 and 24.0 <= lon <= 37.5:
                    pts = raw_blocks.setdefault(current_block, [])
                    if not pts or (abs(pts[-1][0] - lon) > 1e-7 or abs(pts[-1][1] - lat) > 1e-7):
                        pts.append((lon, lat))

    valid_blocks = {}
    for b_name, pts in raw_blocks.items():
        if len(pts) >= 3:
            if pts[0] != pts[-1]:
                pts_closed = pts + [pts[0]]
            else:
                pts_closed = pts
            poly = Polygon(pts_closed)
            if not poly.is_valid:
                poly = poly.buffer(0)
            if not poly.is_empty and poly.area > 0:
                valid_blocks[b_name] = {
                    "name": b_name,
                    "geometry": poly,
                    "meta": block_meta.get(b_name, {"code": "", "ore": "gold"}),
                }
    return valid_blocks


def parse_kml_kmz_bytes(file_bytes: bytes, filename: str) -> dict:
    blocks = {}
    if filename.lower().endswith(".kmz"):
        with zipfile.ZipFile(io.BytesIO(file_bytes), "r") as zf:
            kml_names = [n for n in zf.namelist() if n.lower().endswith(".kml")]
            if not kml_names:
                return blocks
            kml_data = zf.read(kml_names[0])
            gdf = gpd.read_file(io.BytesIO(kml_data), driver="KML")
    else:
        gdf = gpd.read_file(io.BytesIO(file_bytes), driver="KML")

    if gdf.empty:
        return blocks
    gdf = gdf.to_crs(epsg=4326)
    for idx, row in gdf.iterrows():
        geom = row.geometry
        if geom is None or geom.is_empty:
            continue
        if geom.geom_type == "LineString":
            geom = Polygon(list(geom.coords))
        if not geom.is_valid:
            geom = geom.buffer(0)
        b_label = str(row.get("Name") or row.get("name") or f"KML_Block_{idx+1}").strip()
        blocks[b_label] = {
            "name": b_label,
            "geometry": geom,
            "meta": {"code": "KML", "ore": "gold"},
        }
    return blocks


def compute_block_metrics(geom, name: str, meta: dict | None = None) -> dict:
    meta = meta or {}
    gdf_wgs = gpd.GeoDataFrame(geometry=[geom], crs="EPSG:4326")
    centroid = geom.centroid
    utm_zone = int((centroid.x + 180) // 6) + 1
    utm_epsg = 32600 + utm_zone if centroid.y >= 0 else 32700 + utm_zone

    gdf_utm = gdf_wgs.to_crs(epsg=utm_epsg)
    area_sqm = float(gdf_utm.geometry.unary_union.area)
    perim_m = float(gdf_utm.geometry.unary_union.length)

    corners = []
    poly = geom.geoms[0] if geom.geom_type == "MultiPolygon" else geom
    if hasattr(poly, "exterior"):
        coords_wgs = list(poly.exterior.coords)[:-1]
        gdf_pts_utm = gpd.GeoDataFrame(
            geometry=gpd.points_from_xy([p[0] for p in coords_wgs], [p[1] for p in coords_wgs]),
            crs="EPSG:4326",
        ).to_crs(epsg=utm_epsg)
        for i, (pw, pu) in enumerate(zip(coords_wgs, gdf_pts_utm.geometry), start=1):
            corners.append(
                {
                    "الركن": f"P{i}",
                    "Lat": round(pw[1], 6),
                    "Lon": round(pw[0], 6),
                    "UTM_E": round(pu.x, 1),
                    "UTM_N": round(pu.y, 1),
                    "Zone": f"{utm_zone}{'N' if centroid.y >= 0 else 'S'}",
                }
            )

    minx, miny, maxx, maxy = geom.bounds
    return {
        "name": name,
        "geometry": geom,
        "area_sqkm": round(area_sqm / 1_000_000.0, 3),
        "area_feddan": round(area_sqm / 4200.833, 1),
        "perimeter_km": round(perim_m / 1000.0, 2),
        "center_lat": round(float(centroid.y), 6),
        "center_lon": round(float(centroid.x), 6),
        "utm_zone": f"{utm_zone}{'N' if centroid.y >= 0 else 'S'}",
        "bounds": (minx, miny, maxx, maxy),
        "corners": corners,
        "meta": meta,
    }

                {
                    "الركن": f"P{i}",
                    "Lat": round(pw[1], 6),
                    "Lon": round(pw[0], 6),
                    "UTM_E": round(pu.x, 1),
                    "UTM_N": round(pu.y, 1),
                    "Zone": f"{utm_zone}{'N' if centroid.y >= 0 else 'S'}",
                }
            )

    minx, miny, maxx, maxy = geom.bounds
    return {
        "name": name,
        "geometry": geom,
        "area_sqkm": round(area_sqm / 1_000_000.0, 3),
        "area_feddan": round(area_sqm / 4200.833, 1),
        "perimeter_km": round(perim_m / 1000.0, 2),
        "center_lat": round(float(centroid.y), 6),
        "center_lon": round(float(centroid.x), 6),
        "utm_zone": f"{utm_zone}{'N' if centroid.y >= 0 else 'S'}",
        "bounds": (minx, miny, maxx, maxy

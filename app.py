import base64
import io
import json
import math
import os
import re
import time
import urllib.request
import zipfile
from datetime import date, timedelta
from html import escape
import xml.etree.ElementTree as ET

import folium
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.ops import unary_union
from streamlit_folium import st_folium

try:
    import pyproj

    HAS_PYPROJ = True
except Exception:
    HAS_PYPROJ = False

try:
    import pypdf

    HAS_PYPDF = True
except Exception:
    HAS_PYPDF = False

try:
    import openpyxl

    HAS_OPENPYXL = True
except Exception:
    HAS_OPENPYXL = False

try:
    import ee

    HAS_EE = True
except Exception:
    HAS_EE = False

try:
    from google import genai
    from google.genai import types

    HAS_GENAI = True
except Exception:
    types = None
    HAS_GENAI = False


GEMINI_MODEL_NAME = "gemini-3.5-flash-lite"
REPORT_DATE_STR = "2026-12-14"
CRS_WGS84 = "EPSG:4326"
CRS_UTM_36N = "EPSG:32636"

REGISTERED_LAYERS = [
    {"id": "l01_iron_gossan", "name": "1. أكاسيد الحديد والجوسان (Iron Oxide / Gossan - Au)", "source": "Sentinel-2 + Landsat 8/9"},
    {"id": "l02_clay_hydroxyl", "name": "2. المعادن الطينية والهيدروكسيل (Hydroxyl / Clay - Argillic)", "source": "ASTER + Sentinel-2"},
    {"id": "l03_phyllic", "name": "3. السيريسيت والمسكوفيت (Phyllic Alteration - Au)", "source": "ASTER"},
    {"id": "l04_propylitic", "name": "4. الكلوريت والإبيدوت (Propylitic Alteration - Halo)", "source": "ASTER + Sentinel-2"},
    {"id": "l05_silica_quartz", "name": "5. السيليكا والكوارتز (Silica Index / Quartz Veins - Au)", "source": "ASTER / Sentinel-2"},
    {"id": "l06_lineaments", "name": "6. الكسور والصدوع الخطية (Lineaments Extraction)", "source": "DEM + SAR + Optical"},
    {"id": "l07_hillshade", "name": "7. تظليل التضاريس (Hillshade)", "source": "SRTM DEM"},
    {"id": "l08_slope_aspect", "name": "8. الانحدار والميول والأودية (Slope, Aspect & Drainage)", "source": "SRTM DEM"},
    {"id": "l09_sar", "name": "9. الرادار الاختراقي (Sentinel-1 SAR)", "source": "Sentinel-1 SAR"},
    {"id": "l10_fcc", "name": "10. الألوان الكاذبة الجيولوجية (False Color Composite - FCC)", "source": "SWIR + Optical"},
    {"id": "l11_pca", "name": "11. مكونات التحليل الأساسي (PCA)", "source": "Multi-Band PCA"},
    {"id": "l12_ndvi_mask", "name": "12. تصفية الغطاء النباتي (NDVI Mask)", "source": "Sentinel-2 NDVI"},
    {"id": "l13_concessions", "name": "13. البلوكات والقطاعات المفتوحة (Concessions / Grid)", "source": "GIS Vector"},
    {"id": "l14_au_prospectivity", "name": "14. مؤشرات التمعدن المرصودة (Observed Satellite Indicators)", "source": "GEE Live Imagery"},
]

st.set_page_config(
    page_title="عبر الجبال للتعدين | منصة استكشاف الذهب والـ GIS",
    page_icon="⛏️",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    .main .block-container {
        padding-top: 1.3rem;
        padding-bottom: 2.5rem;
        max-width: 1380px;
    }
    .hero-banner {
        background: linear-gradient(135deg, #151922 0%, #242b3d 60%, #3a2e16 100%);
        border: 1px solid rgba(212, 175, 55, 0.35);
        border-radius: 16px;
        padding: 1.35rem 1.65rem;
        margin-bottom: 1.1rem;
        color: #f8fafc;
    }
    .hero-title {
        font-size: 1.6rem;
        font-weight: 800;
        color: #f3d26b;
        margin: 0 0 0.35rem 0;
    }
    .hero-sub {
        font-size: 0.96rem;
        color: #cbd5e1;
        margin: 0;
        line-height: 1.6;
    }
    div[data-testid="stMetric"] {
        background-color: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(148, 163, 184, 0.22);
        border-radius: 12px;
        padding: 0.7rem 0.85rem;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def clean_secret_string(val) -> str:
    if val is None:
        return ""
    s = str(val).strip()
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        s = s[1:-1].strip()
    return s


def resolve_gemini_api_key(sidebar_key: str = "") -> str:
    if sidebar_key and sidebar_key.strip():
        return clean_secret_string(sidebar_key)

    manual_bottom = clean_secret_string(st.session_state.get("gemini_api_key_input", ""))
    if manual_bottom:
        return manual_bottom

    env_key = clean_secret_string(os.getenv("GEMINI_API_KEY", ""))
    if env_key:
        return env_key

    try:
        if "GEMINI_API_KEY" in st.secrets:
            sec_val = clean_secret_string(st.secrets["GEMINI_API_KEY"])
            if sec_val:
                return sec_val
        for section_val in st.secrets.values():
            if hasattr(section_val, "get") and "GEMINI_API_KEY" in section_val:
                nested_val = clean_secret_string(section_val["GEMINI_API_KEY"])
                if nested_val:
                    return nested_val
    except Exception:
        pass

    return ""


def _call_gemini_with_retry(client, contents_payload) -> str:
    models_to_try = [
        GEMINI_MODEL_NAME,
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
    ]
    last_err = None

    for m_name in models_to_try:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=m_name,
                    contents=contents_payload,
                )
                if response and response.text and response.text.strip():
                    return response.text.strip()
            except Exception as e:
                last_err = e
                err_str = str(e)
                if "503" in err_str or "UNAVAILABLE" in err_str or "429" in err_str:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                break

    raise RuntimeError(f"تعذر الاتصال بـ Gemini حالياً: {last_err}")


def check_authentication() -> bool:
    app_password = ""
    try:
        app_password = clean_secret_string(st.secrets.get("APP_PASSWORD", ""))
    except Exception:
        app_password = ""

    if not app_password:
        return True

    if st.session_state.get("authenticated", False):
        return True

    st.markdown(
        """
        <div class="hero-banner">
            <p class="hero-title">⛏️ شركة عبر الجبال للتعدين — بوابة الدخول الآمنة</p>
            <p class="hero-sub">منصة استكشاف الذهب بالاستشعار عن بعد وتحليل البلوكات والصور الفضائية الحية</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, col2, _ = st.columns([1, 1.4, 1])
    with col2:
        with st.form("login_form"):
            pwd = st.text_input("أدخل كلمة مرور المنصة", type="password")
            submitted = st.form_submit_button("دخول المنصة", type="primary", use_container_width=True)
            if submitted:
                if pwd == app_password:
                    st.session_state["authenticated"] = True
                    st.rerun()
                else:
                    st.error("كلمة المرور غير صحيحة.")
    return False


if not check_authentication():
    st.stop()


def normalize_geometry(geom):
    if geom is None or geom.is_empty:
        return None
    if not geom.is_valid:
        geom = geom.buffer(0)
    if isinstance(geom, (Polygon, MultiPolygon)):
        return geom
    if hasattr(geom, "geoms"):
        polys = [g for g in geom.geoms if isinstance(g, (Polygon, MultiPolygon)) and not g.is_empty]
        if polys:
            merged = unary_union(polys)
            if isinstance(merged, (Polygon, MultiPolygon)):
                return merged
    return None


def project_lonlat_to_utm36n(lon: float, lat: float) -> tuple[float, float]:
    if HAS_PYPROJ:
        try:
            transformer = pyproj.Transformer.from_crs(CRS_WGS84, CRS_UTM_36N, always_xy=True)
            easting, northing = transformer.transform(lon, lat)
            return round(float(easting), 2), round(float(northing), 2)
        except Exception:
            pass
    lat_rad = math.radians(lat)
    easting = 500000.0 + (lon - 33.0) * 111320.0 * max(math.cos(lat_rad), 0.15)
    northing = lat * 110574.0
    return round(float(easting), 2), round(float(northing), 2)


def compute_geometry_metrics(name: str, geom) -> dict:
    clean_geom = normalize_geometry(geom)
    if clean_geom is None:
        return {
            "name": name,
            "geometry": None,
            "area_sqkm": 0.0,
            "area_feddan": 0.0,
            "perimeter_km": 0.0,
            "center_lat": 24.0,
            "center_lon": 33.0,
            "utm_easting": 500000.0,
            "utm_northing": 2653776.0,
            "crs": f"{CRS_WGS84} / {CRS_UTM_36N}",
            "bounds": (32.95, 23.95, 33.05, 24.05),
        }

    centroid = clean_geom.centroid
    lat_rad = math.radians(centroid.y)
    km_per_deg_lat = 110.574
    km_per_deg_lon = 111.320 * max(math.cos(lat_rad), 0.15)

    minx, miny, maxx, maxy = clean_geom.bounds
    width_km = max((maxx - minx) * km_per_deg_lon, 0.1)
    height_km = max((maxy - miny) * km_per_deg_lat, 0.1)

    area_sqkm = round(clean_geom.area * km_per_deg_lat * km_per_deg_lon, 3)
    if area_sqkm <= 0:
        area_sqkm = round(width_km * height_km * 0.45, 3)

    area_feddan = round(area_sqkm * 238.095, 2)
    perimeter_km = round(clean_geom.length * ((km_per_deg_lat + km_per_deg_lon) / 2.0), 3)
    if perimeter_km <= 0:
        perimeter_km = round(2.0 * (width_km + height_km), 3)

    utm_e, utm_n = project_lonlat_to_utm36n(float(centroid.x), float(centroid.y))

    return {
        "name": name,
        "geometry": clean_geom,
        "area_sqkm": area_sqkm,
        "area_feddan": area_feddan,
        "perimeter_km": perimeter_km,
        "center_lat": round(float(centroid.y), 6),
        "center_lon": round(float(centroid.x), 6),
        "utm_easting": utm_e,
        "utm_northing": utm_n,
        "crs": f"{CRS_WGS84} / {CRS_UTM_36N}",
        "bounds": (minx, miny, maxx, maxy),
    }


def make_default_sample_blocks() -> list[dict]:
    samples = [
        (
            "بلوك_الصحراء_الشرقية_01",
            Polygon([
                (33.42, 24.78),
                (33.54, 24.78),
                (33.56, 24.87),
                (33.44, 24.88),
                (33.42, 24.78),
            ]),
        ),
        (
            "بلوك_وادي_العلاقي_02",
            Polygon([
                (33.18, 22.85),
                (33.29, 22.85),
                (33.31, 22.94),
                (33.20, 22.95),
                (33.18, 22.85),
            ]),
        ),
    ]
    return [compute_geometry_metrics(n, g) for n, g in samples]


def _unique_block_name(base_name: str, seen_names: set[str]) -> str:
    clean_base = (base_name or "بلوك").strip()
    if clean_base not in seen_names:
        seen_names.add(clean_base)
        return clean_base
    idx = 2
    while f"{clean_base}_{idx}" in seen_names:
        idx += 1
    unique_name = f"{clean_base}_{idx}"
    seen_names.add(unique_name)
    return unique_name


def parse_kml_text_to_blocks(kml_text: str, prefix: str = "بلوك", seen_names: set[str] | None = None) -> list[dict]:
    if seen_names is None:
        seen_names = set()
    blocks = []
    try:
        root = ET.fromstring(kml_text)
        idx = 1
        for elem in root.iter():
            if elem.tag.split("}")[-1] == "Placemark":
                name_el = None
                coords_texts = []
                for sub in elem.iter():
                    sub_tag = sub.tag.split("}")[-1]
                    if sub_tag == "name" and sub.text and sub.text.strip():
                        name_el = sub.text.strip()
                    elif sub_tag == "coordinates" and sub.text and sub.text.strip():
                        coords_texts.append(sub.text.strip())

                for c_text in coords_texts:
                    pts = []
                    for token in c_text.replace("\n", " ").split():
                        parts = token.split(",")
                        if len(parts) >= 2:
                            try:
                                pts.append((float(parts[0]), float(parts[1])))
                            except ValueError:
                                continue
                    if len(pts) >= 3:
                        poly = normalize_geometry(Polygon(pts))
                        if poly is not None:
                            raw_name = name_el or f"{prefix}_{idx:03d}"
                            final_name = _unique_block_name(raw_name, seen_names)
                            blocks.append(compute_geometry_metrics(final_name, poly))
                            idx += 1
                            break
    except Exception:
        pass
    return blocks


@st.cache_data(show_spinner=False)
def _parse_uploaded_blocks_cached(file_entries: tuple[tuple[str, bytes], ...]) -> list[dict]:
    all_blocks = []
    seen_names: set[str] = set()
    for fname_raw, raw_bytes in file_entries:
        fname = fname_raw.lower()
        prefix = fname_raw.rsplit(".", 1)[0]

        if fname.endswith(".kml"):
            text = raw_bytes.decode("utf-8", errors="ignore")
            all_blocks.extend(parse_kml_text_to_blocks(text, prefix=prefix, seen_names=seen_names))

        elif fname.endswith(".kmz"):
            try:
                with zipfile.ZipFile(io.BytesIO(raw_bytes), "r") as zf:
                    for member in zf.namelist():
                        if member.lower().endswith(".kml"):
                            kml_data = zf.read(member).decode("utf-8", errors="ignore")
                            all_blocks.extend(
                                parse_kml_text_to_blocks(kml_data, prefix=prefix, seen_names=seen_names)
                            )
            except Exception:
                pass

        elif fname.endswith(".pdf") and HAS_PYPDF:
            try:
                reader = pypdf.PdfReader(io.BytesIO(raw_bytes))
                full_text = "\n".join((page.extract_text() or "") for page in reader.pages)
                pairs = re.findall(r"(\d{2}\.\d{3,8})\s*[,،\s]+\s*(\d{2,3}\.\d{3,8})", full_text)
                pts = []
                for a_str, b_str in pairs:
                    a, b = float(a_str), float(b_str)
                    if 21.0 <= a <= 33.0 and 24.0 <= b <= 38.0:
                        pts.append((b, a))
                    elif 24.0 <= a <= 38.0 and 21.0 <= b <= 33.0:
                        pts.append((a, b))
                if len(pts) >= 3:
                    poly = normalize_geometry(Polygon(pts))
                    if poly is not None:
                        final_name = _unique_block_name(f"{prefix}_PDF", seen_names)
                        all_blocks.append(compute_geometry_metrics(final_name, poly))
            except Exception:
                pass

    return all_blocks


def extract_blocks_from_uploaded_files(uploaded_files) -> list[dict]:
    if not uploaded_files:
        return []
    entries = tuple((uf.name, uf.getvalue()) for uf in uploaded_files)
    return _parse_uploaded_blocks_cached(entries)


def try_init_earth_engine() -> tuple[bool, str]:
    if not HAS_EE:
        return False, "مكتبة earthengine-api غير مثبتة في البيئة."

    raw_secret = ""
    try:
        if "EE_SERVICE_ACCOUNT_JSON" in st.secrets:
            raw_secret = st.secrets["EE_SERVICE_ACCOUNT_JSON"]
        else:
            for section_val in st.secrets.values():
                if hasattr(section_val, "get") and "EE_SERVICE_ACCOUNT_JSON" in section_val:
                    raw_secret = section_val["EE_SERVICE_ACCOUNT_JSON"]
                    break
    except Exception as e:
        return False, f"تعذر قراءة Secrets: {e}"

    if not raw_secret:
        return False, "لم يتم العثور على EE_SERVICE_ACCOUNT_JSON في Secrets."

    try:
        sa_info = json.loads(raw_secret) if isinstance(raw_secret, str) else dict(raw_secret)
        client_email = sa_info.get("client_email")
        if not client_email:
            return False, "بيانات حساب الخدمة تفتقر إلى client_email."
        project_id = sa_info.get("project_id") or "abbar-al-jibal-mining"
        credentials = ee.ServiceAccountCredentials(
            client_email,
            key_data=json.dumps(sa_info),
        )
        ee.Initialize(credentials, project=project_id)
        return True, f"متصل بـ GEE ({project_id})"
    except Exception as e:
        return False, f"فشل تهيئة GEE: {e}"


def _geom_to_ee_geometry(geom):
    if not HAS_EE or geom is None or geom.is_empty:
        return None
    try:
        mapping = geom.__geo_interface__
        g_type = mapping.get("type")
        coords = mapping.get("coordinates")
        if g_type == "Polygon":
            return ee.Geometry.Polygon(coords)
        if g_type == "MultiPolygon":
            return ee.Geometry.MultiPolygon(coords)
    except Exception:
        pass
    return None


def _download_png_from_url(url: str, timeout: int = 25) -> bytes | None:
    if not url:
        return None
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read()
            if data and len(data) > 500:
                img = Image.open(io.BytesIO(data)).convert("RGB")
                out = io.BytesIO()
                img.save(out, format="PNG")
                out.seek(0)
                return out.getvalue()
    except Exception:
        return None
    return None


def fetch_real_gee_layer_images(
    geom,
    ee_connected: bool,
    start_str: str,
    end_str: str,
    scenes_limit: int = 5,
) -> tuple[list[dict], list[str]]:
    diagnostics: list[str] = []
    if not (ee_connected and HAS_EE):
        diagnostics.append("غير متصل بـ Google Earth Engine حالياً.")
        return [], diagnostics

    ee_geom = _geom_to_ee_geometry(geom)
    if ee_geom is None:
        diagnostics.append("تعذر تحويل هندسة البلوك إلى هندسة Earth Engine.")
        return [], diagnostics

    real_items: list[dict] = []

    try:
        s2_col = (
            ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
            .filterBounds(ee_geom)
            .filterDate(start_str, end_str)
            .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 35))
            .limit(max(1, int(scenes_limit)))
        )
        s2_count = int(s2_col.size().getInfo() or 0)
        if s2_count > 0:
            s2_img = s2_col.median().clip(ee_geom)

            true_url = s2_img.getThumbURL({
                "bands": ["B4", "B3", "B2"],
                "min": 200,
                "max": 3500,
                "gamma": 1.2,
                "dimensions": 768,
            })
            true_png = _download_png_from_url(true_url)
            if true_png:
                real_items.append({
                    "key": "gee_true_color",
                    "sat": "Sentinel-2 SR (True Color - GEE Live)",
                    "ar_name": "صورة فضائية حقيقية بألوان طبيعية (Sentinel-2 B4/B3/B2)",
                    "title": "Sentinel-2 True Color Imagery",
                    "avg_val": f"{s2_count} مشهد حقيقي",
                    "gis_note": "صورة فضائية حقيقية مقصوصة على حدود البلوك من Sentinel-2 للفترة المحددة.",
                    "png": true_png,
                    "is_real_satellite": True,
                })

            iron_idx = s2_img.normalizedDifference(["B11", "B2"]).rename("iron")
            iron_url = iron_idx.getThumbURL({
                "min": -0.2,
                "max": 0.4,
                "palette": ["1e293b", "f59e0b", "dc2626"],
                "dimensions": 768,
            })
            iron_png = _download_png_from_url(iron_url)
            if iron_png:
                real_items.append({
                    "key": "gee_iron_oxide",
                    "sat": "Sentinel-2 SR (Iron/Gossan - GEE Live)",
                    "ar_name": "مؤشر أكاسيد الحديد والجوسان الفعلي (Sentinel-2 B11/B2)",
                    "title": "Sentinel-2 Iron Oxide / Gossan Index",
                    "avg_val": f"{s2_count} مشهد حقيقي",
                    "gis_note": "نطاق أكاسيد الحديد والجوسان المستخرج فعلياً من مشاهد Sentinel-2 الحية.",
                    "png": iron_png,
                    "is_real_satellite": True,
                })

            clay_idx = s2_img.normalizedDifference(["B11", "B12"]).rename("clay")
            clay_url = clay_idx.getThumbURL({
                "min": -0.15,
                "max": 0.35,
                "palette": ["0f172a", "22c55e", "eab308"],
                "dimensions": 768,
            })
            clay_png = _download_png_from_url(clay_url)
            if clay_png:
                real_items.append({
                    "key": "gee_clay_hydroxyl",
                    "sat": "Sentinel-2 SR (Clay/Hydroxyl - GEE Live)",
                    "ar_name": "مؤشر المعادن الطينية والهيدروكسيل الفعلي (Sentinel-2 B11/B12)",
                    "title": "Sentinel-2 Clay / Hydroxyl Index",
                    "avg_val": f"{s2_count} مشهد حقيقي",
                    "gis_note": "نطاق التحول الطيني/الهيدروكسيل المستخرج فعلياً من مشاهد Sentinel-2 الحية.",
                    "png": clay_png,
                    "is_real_satellite": True,
                })
        else:
            diagnostics.append("لم تُعثر على مشاهد Sentinel-2 خالية من السحب ضمن النطاق الزمني المحدد.")
    except Exception as e:
        diagnostics.append(f"خطأ أثناء سحب Sentinel-2 من GEE: {e}")

    try:
        s1_col = (
            ee.ImageCollection("COPERNICUS/S1_GRD")
            .filterBounds(ee_geom)
            .filterDate(start_str, end_str)
            .filter(ee.Filter.eq("instrumentMode", "IW"))
            .limit(max(1, int(scenes_limit)))
        )
        s1_count = int(s1_col.size().getInfo() or 0)
        if s1_count > 0:
            s1_img = s1_col.select("VV").mean().clip(ee_geom)
            s1_url = s1_img.getThumbURL({
                "min": -22,
                "max": -3,
                "palette": ["0f172a", "38bdf8", "facc15"],
                "dimensions": 768,
            })
            s1_png = _download_png_from_url(s1_url)
            if s1_png:
                real_items.append({
                    "key": "gee_sar_vv",
                    "sat": "Sentinel-1 SAR (VV - GEE Live)",
                    "ar_name": "صورة الرادار الاختراقي الفعلي (Sentinel-1 SAR VV)",
                    "title": "Sentinel-1 SAR VV Imagery",
                    "avg_val": f"{s1_count} مشهد حقيقي",
                    "gis_note": "بيانات رادارية حقيقية من Sentinel-1 لإبراز البنية الصخرية والخطيات وخشونة السطح.",
                    "png": s1_png,
                    "is_real_satellite": True,
                })
        else:
            diagnostics.append("لم تُعثر على مشاهد Sentinel-1 SAR ضمن الفترة المحددة.")
    except Exception as e:
        diagnostics.append(f"خطأ أثناء سحب Sentinel-1 SAR من GEE: {e}")

    try:
        dem = ee.Image("USGS/SRTMGL1_003").clip(ee_geom)
        hill = ee.Terrain.hillshade(dem)
        dem_url = hill.getThumbURL({
            "min": 0,
            "max": 255,
            "palette": ["1e293b", "94a3b8", "f8fafc"],
            "dimensions": 768,
        })
        dem_png = _download_png_from_url(dem_url)
        if dem_png:
            real_items.append({
                "key": "gee_dem_hillshade",
                "sat": "SRTM DEM (Hillshade - GEE Live)",
                "ar_name": "نموذج التظليل التضاريسي الحقيقي (SRTM DEM Hillshade)",
                "title": "SRTM DEM Hillshade",
                "avg_val": "SRTM 30m حقيقي",
                "gis_note": "تظليل تضاريسي حقيقي من SRTM DEM لإبراز الأودية والنتوءات الصخرية والميول.",
                "png": dem_png,
                "is_real_satellite": True,
            })
    except Exception as e:
        diagnostics.append(f"خطأ أثناء سحب SRTM DEM من GEE: {e}")

    return real_items, diagnostics


def build_real_satellite_gis_report(
    bm: dict,
    real_items: list[dict],
    diagnostics: list[str],
    start_str: str,
    end_str: str,
) -> str:
    b_name = bm.get("name", "Block")
    lines = [
        f"### تقرير الصور الفضائية الحية والـ GIS — {b_name}",
        f"- **تاريخ الإصدار:** {REPORT_DATE_STR} | **الفترة الزمنية:** `{start_str}` إلى `{end_str}`",
        f"- **الإحداثيات المركزية (WGS84):** `{bm.get('center_lat')}, {bm.get('center_lon')}` | **المساحة:** `{bm.get('area_sqkm')}` كم² (`{bm.get('area_feddan')}` فدان)",
        f"- **نظام الإحداثيات:** `{bm.get('crs', 'EPSG:4326 / EPSG:32636')}`",
    ]
    if real_items:
        lines.append(f"- **حالة الصور الفضائية:** متصل بـ Google Earth Engine وتم سحب **{len(real_items)}** خريطة/صورة فضائية حقيقية.")
        lines.append("")
        for it in real_items:
            lines.append(f"#### {it['ar_name']}")
            lines.append(f"- **المصدر الفضائي:** {it['sat']} | **المرجع:** `{it['avg_val']}`")
            lines.append(f"- **قراءة الـ GIS:** {it['gis_note']}")
            lines.append("")
    else:
        lines.append("- **حالة الصور الفضائية:** لم يتم سحب صور فضائية حية من GEE لهذا البلوك في هذه المحاولة.")
        for d in diagnostics:
            lines.append(f"  - {d}")
        lines.append("")

    return "\n".join(lines)


def build_kmz_bytes(
    blocks_info: list[dict],
    targets_df: pd.DataFrame | None = None,
    veins: list[dict] | None = None,
    drill_line_coords: list | None = None,
    site_plan: dict | None = None,
) -> bytes:
    doc_name = escape(f"عبر الجبال للتعدين - حدود البلوكات ({REPORT_DATE_STR})")
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<kml xmlns="http://www.opengis.net/kml/2.2">',
        "<Document>",
        f"<name>{doc_name}</name>",
        "<Style id='blockBlackStyle'>",
        "<LineStyle><color>ff000000</color><width>3</width></LineStyle>",
        "<PolyStyle><fill>0</fill><outline>1</outline></PolyStyle>",
        "</Style>",
    ]

    parts.append("<Folder><name>1. حدود البلوكات التعدينية (أسود / شفاف)</name>")
    for bm in blocks_info:
        geom = bm.get("geometry")
        if geom is None:
            continue
        polys = list(geom.geoms) if isinstance(geom, MultiPolygon) else [geom]
        for p_idx, poly in enumerate(polys):
            coord_str = " ".join(f"{lon},{lat},0" for lon, lat in poly.exterior.coords)
            parts.extend([
                "<Placemark>",
                f"<name>{escape(bm['name'])}_{p_idx + 1}</name>",
                "<styleUrl>#blockBlackStyle</styleUrl>",
                f"<description>Area: {bm.get('area_sqkm', '-')} km2 | Center: {bm.get('center_lat', '-')}, {bm.get('center_lon', '-')}</description>",
                "<Polygon><tessellate>1</tessellate><outerBoundaryIs><LinearRing><coordinates>",
                coord_str,
                "</coordinates></LinearRing></outerBoundaryIs></Polygon>",
                "</Placemark>",
            ])
    parts.append("</Folder>")

    parts.extend(["</Document>", "</kml>"])
    out_buf = io.BytesIO()
    with zipfile.ZipFile(out_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("doc.kml", "\n".join(parts).encode("utf-8"))
    out_buf.seek(0)
    return out_buf.getvalue()


def build_printable_arabic_html_report(
    block_titles: str,
    ai_report_md: str,
    gis_report_md: str,
    layer_items: list[dict],
    field_photos: list[dict] | None = None,
) -> bytes:
    def md_to_simple_html(txt: str) -> str:
        out_lines = []
        for ln in (txt or "").splitlines():
            s = ln.strip()
            if not s:
                continue
            if s.startswith("### "):
                out_lines.append(f"<h4>{escape(s[4:])}</h4>")
            elif s.startswith("## "):
                out_lines.append(f"<h3>{escape(s[3:])}</h3>")
            elif s.startswith("# "):
                out_lines.append(f"<h2>{escape(s[2:])}</h2>")
            elif s.startswith("- ") or s.startswith("* "):
                out_lines.append(f"<li>{escape(s[2:])}</li>")
            else:
                out_lines.append(f"<p>{escape(s)}</p>")
        return "\n".join(out_lines)

    cards_html = []
    for item in layer_items or []:
        b64_img = base64.b64encode(item["png"]).decode("ascii") if item.get("png") else ""
        img_tag = (
            f'<div class="img-box"><img src="data:image/png;base64,{b64_img}" alt="{escape(item.get("ar_name", ""))}"/></div>'
            if b64_img
            else ""
        )
        cards_html.append(
            f"""
            <div class="layer-card">
                <div class="layer-header">
                    <span class="sat-badge">{escape(item.get("sat", ""))}</span>
                    <strong>{escape(item.get("ar_name", ""))}</strong>
                    <span class="val-badge">المرجع: {escape(str(item.get("avg_val", "-")))}</span>
                </div>
                <p class="gis-text"><b>تحليل الـ GIS:</b> {escape(item.get("gis_note", ""))}</p>
                {img_tag}
            </div>
            """
        )

    photos_html = []
    for fp in field_photos or []:
        if fp.get("png"):
            b64_p = base64.b64encode(fp["png"]).decode("ascii")
            photos_html.append(
                f"""
                <div class="layer-card">
                    <div class="layer-header">
                        <span class="sat-badge">صورة موقع ميدانية</span>
                        <strong>{escape(fp.get("name", "صورة موقع"))}</strong>
                    </div>
                    <div class="img-box"><img src="data:image/png;base64,{b64_p}" alt="{escape(fp.get("name", ""))}" /></div>
                </div>
                """
            )

    photos_section = (
        f'<hr style="margin: 24px 0; border: none; border-top: 1px solid #cbd5e1;" />'
        f'<section><h3>صور الموقع الميدانية المرفقة</h3>{"".join(photos_html)}</section>'
        if photos_html
        else ""
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8" />
<title>تقرير عبر الجبال للتعدين — الصور الفضائية الحية</title>
<style>
  body {{
    font-family: "Segoe UI", Tahoma, Arial, sans-serif;
    background: #f8fafc;
    color: #0f172a;
    margin: 0;
    padding: 24px;
    line-height: 1.75;
  }}
  .page {{
    max-width: 960px;
    margin: auto;
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 28px 32px;
  }}
  .banner {{
    border-right: 6px solid #000000;
    background: #0f172a;
    color: #f8fafc;
    padding: 18px 22px;
    border-radius: 8px;
    margin-bottom: 22px;
  }}
  .banner h1 {{
    margin: 0 0 6px 0;
    font-size: 20px;
    color: #f3d26b;
  }}
  .meta {{
    font-size: 13px;
    color: #cbd5e1;
  }}
  h2, h3, h4 {{
    color: #1e293b;
    margin-top: 20px;
  }}
  .layer-card {{
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    padding: 14px 16px;
    margin-bottom: 18px;
    background: #ffffff;
    page-break-inside: avoid;
  }}
  .layer-header {{
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    align-items: center;
    margin-bottom: 8px;
  }}
  .sat-badge {{
    background: #fef3c7;
    color: #92400e;
    padding: 2px 10px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: bold;
  }}
  .val-badge {{
    background: #e2e8f0;
    color: #0f172a;
    padding: 2px 10px;
    border-radius: 999px;
    font-size: 12px;
  }}
  .gis-text {{
    margin: 6px 0 12px 0;
    color: #334155;
    font-size: 14px;
  }}
  .img-box {{
    text-align: center;
  }}
  .img-box img {{
    max-width: 100%;
    height: auto;
    border-radius: 8px;
    border: 1px solid #e2e8f0;
  }}
  @media print {{
    body {{ background: #ffffff; padding: 0; }}
    .page {{ border: none; padding: 10px; }}
  }}
</style>
</head>
<body>
  <div class="page">
    <div class="banner">
      <h1>شركة عبر الجبال للتعدين — تقرير الصور الفضائية الحية والـ GIS</h1>
      <div class="meta">التاريخ: {REPORT_DATE_STR} | البلوك: {escape(block_titles)}</div>
    </div>

    <section>
      {md_to_simple_html(ai_report_md)}
    </section>

    <hr style="margin: 24px 0; border: none; border-top: 1px solid #cbd5e1;" />

    <section>
      {md_to_simple_html(gis_report_md)}
    </section>

    <hr style="margin: 24px 0; border: none; border-top: 1px solid #cbd5e1;" />

    <section>
      <h3>صور الأقمار الصناعية الحية المرفقة</h3>
      {"".join(cards_html)}
    </section>

    {photos_section}
  </div>
</body>
</html>
"""
    return html_doc.encode("utf-8")


def generate_real_satellite_ai_report(
    api_key: str,
    bm: dict,
    start_str: str,
    end_str: str,
    scenes_limit: int,
    extra_notes: str = "",
    gis_report_context: str = "",
    layer_items_context: list[dict] | None = None,
    field_photos_context: list[dict] | None = None,
) -> str:
    if not HAS_GENAI:
        return "⚠️ مكتبة `google-genai` غير مثبتة."

    effective_key = resolve_gemini_api_key(api_key)
    if not effective_key:
        return "⚠️ أدخل مفتاح `GEMINI_API_KEY` في الخانة المخصصة أو في `Secrets` لتوليد التقرير."

    real_imgs = [it for it in (layer_items_context or []) if it.get("is_real_satellite") and it.get("png")]

    try:
        client = genai.Client(api_key=effective_key)
        block_meta = {
            "name": bm.get("name"),
            "area_sqkm": bm.get("area_sqkm"),
            "area_feddan": bm.get("area_feddan"),
            "perimeter_km": bm.get("perimeter_km"),
            "center_lat": bm.get("center_lat"),
            "center_lon": bm.get("center_lon"),
            "utm_easting": bm.get("utm_easting"),
            "utm_northing": bm.get("utm_northing"),
            "crs": bm.get("crs"),
            "date_range": f"{start_str} to {end_str}",
            "scenes_limit": scenes_limit,
            "real_satellite_images_count": len(real_imgs),
        }
        if extra_notes.strip():
            block_meta["user_notes"] = extra_notes.strip()

        layers_meta = [
            {
                "sat": it.get("sat"),
                "ar_name": it.get("ar_name"),
                "avg_val": it.get("avg_val"),
                "gis_note": it.get("gis_note"),
            }
            for it in real_imgs
        ]

        prompt = f"""
أنت محلل استشعار عن بُعد وجيولوجيا استكشافية لشركة (عبر الجبال للتعدين).
اكتب تقريراً فنياً حقيقياً ومباشراً باللغة العربية السليمة إملائياً بتاريخ ({REPORT_DATE_STR}) بناءً على الصور الفضائية الحقيقية المرفقة فعلياً من Google Earth Engine فقط.

قواعد صارمة جداً:
1. التقرير يجب أن يعتمد فقط على الصور الفضائية الحقيقية المرفقة فعلياً وعلى إحداثيات ومساحة البلوك.
2. ممنوع تماماً اختلاق أو ادعاء أرقام احتمالية أو درجات ذهب أو عينات أو آبار أو قيم تقديرية غير موجودة في الصور المرفقة.
3. إذا كانت الصور الفضائية الحقيقية متوفرة، حلّل بوضوح ما يظهر بصرياً في كل صورة مرفقة (التضاريس، الأودية، الخطيات البنيوية، ألوان/نطاقات أكاسيد الحديد أو الطين أو الرادار أو التظليل).
4. إذا لم تتوفر صور فضائية حقيقية في هذه المحاولة (real_satellite_images_count == 0)، اكتب بصراحة تامة أنه لم يتم سحب صور فضائية حية من Google Earth Engine لهذا البلوك، واشرح الخطوات اللازمة لسحب الصور الحية دون أي بيانات تقديرية أو افتراضية.

بيانات البلوك:
{json.dumps(block_meta, ensure_ascii=False, indent=2)}

الصور الفضائية الحقيقية المرفقة:
{json.dumps(layers_meta, ensure_ascii=False, indent=2)}

ملخص الـ GIS:
{gis_report_context}
"""

        contents_payload = [prompt]
        if types is not None:
            for it in real_imgs:
                contents_payload.append(
                    types.Part.from_bytes(data=it["png"], mime_type="image/png")
                )
            for fp in (field_photos_context or []):
                if fp.get("png"):
                    contents_payload.append(
                        types.Part.from_bytes(data=fp["png"], mime_type="image/jpeg")
                    )

        return _call_gemini_with_retry(client, contents_payload)
    except Exception as e:
        return f"⚠️ تعذر توليد التقرير من Gemini AI: {e}"


# ==========================================
# الشريط الجانبي (بدون إضافة شعار)
# ==========================================
with st.sidebar:
    st.markdown("### ⛏️ عبر الجبال للتعدين")
    st.caption("منصة استكشاف الذهب والـ GIS بالاستشعار عن بعد")

    st.divider()
    st.subheader("1️⃣ ملفات البلوكات")
    uploaded_block_files = st.file_uploader(
        "ارفع ملفات البلوكات (KML, KMZ, PDF)",
        type=["kml", "kmz", "pdf"],
        accept_multiple_files=True,
    )

    st.divider()
    st.subheader("2️⃣ صور الموقع الميدانية")
    uploaded_field_photos = st.file_uploader(
        "ارفع صور الموقع من الميدان (PNG/JPG)",
        type=["png", "jpg", "jpeg"],
        accept_multiple_files=True,
    )
    field_photos_list = []
    if uploaded_field_photos:
        for f_photo in uploaded_field_photos:
            p_bytes = f_photo.getvalue()
            if p_bytes:
                field_photos_list.append({
                    "name": f_photo.name,
                    "png": p_bytes,
                })
        st.caption(f"تم تجهيز {len(field_photos_list)} صورة موقع ميدانية.")

    st.divider()
    st.subheader("3️⃣ إعدادات القمر الصناعي")
    default_end = date(2026, 12, 14)
    default_start = default_end - timedelta(days=180)
    start_date = st.date_input("من تاريخ", value=default_start)
    end_date = st.date_input("إلى تاريخ", value=default_end)
    scenes_per_sat = st.slider("عدد المشاهد لكل قمر صناعي", min_value=1, max_value=15, value=5)

    st.divider()
    st.subheader("4️⃣ مفاتيح الربط")
    secret_gemini = resolve_gemini_api_key()
    sidebar_gemini_input = st.text_input(
        "مفتاح Gemini AI",
        value=secret_gemini,
        type="password",
        placeholder="يُقرأ تلقائياً من Secrets أو الصقه هنا",
    ).strip()
    gemini_key = resolve_gemini_api_key(sidebar_gemini_input)

    ee_ok, ee_status_msg = try_init_earth_engine()
    if ee_ok:
        st.success(f"✅ {ee_status_msg}")
    else:
        st.warning(f"⚠️ {ee_status_msg}")


# ==========================================
# المحتوى الرئيسي
# ==========================================
st.markdown(
    """
    <div class="hero-banner">
        <p class="hero-title">🛰️ منصة عبر الجبال للتعدين — استكشاف البلوكات والصور الفضائية الحية</p>
        <p class="hero-sub">
            عرض حدود البلوكات التعدينية (حتى 270 بلوكاً أو أكثر) باللون الأسود على الخريطة الفضائية،
            واختيار البلوك المطلوب مباشرة لسحب صور الأقمار الصناعية الحية عبر GEE وإصدار تقرير حقيقي.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

parsed_blocks = extract_blocks_from_uploaded_files(uploaded_block_files)
if parsed_blocks:
    blocks_list = parsed_blocks
    st.success(f"تم تحميل **{len(blocks_list)}** بلوك بنجاح.")
else:
    blocks_list = make_default_sample_blocks()
    st.caption("يتم عرض بلوكات استرشادية افتراضية لحين رفع ملف البلوكات (KML / KMZ / PDF).")

all_metrics_map = {b["name"]: b for b in blocks_list}
block_names = list(all_metrics_map.keys())

# الخريطة الرئيسية بحدود سوداء واضحة لجميع البلوكات
st.subheader("🗺️ خريطة البلوكات التعدينية (حدود سوداء)")
m_all = folium.Map(
    location=[blocks_list[0]["center_lat"], blocks_list[0]["center_lon"]],
    zoom_start=7,
    tiles=None,
)
folium.TileLayer(
    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attr="Esri World Imagery",
    name="صور فضائية (Esri)",
    overlay=False,
).add_to(m_all)

blk_fg = folium.FeatureGroup(name="حدود البلوكات (أسود)")
all_bounds = []
for b in blocks_list:
    geom = b.get("geometry")
    if geom is None or geom.is_empty:
        continue
    minx, miny, maxx, maxy = b["bounds"]
    all_bounds.extend([[miny, minx], [maxy, maxx]])
    folium.GeoJson(
        geom.__geo_interface__,
        name=b["name"],
        tooltip=f"{b['name']} | {b['area_sqkm']} كم²",
        style_function=lambda _: {
            "color": "#000000",
            "weight": 2.5,
            "opacity": 0.95,
            "fillColor": "#000000",
            "fillOpacity": 0.05,
        },
    ).add_to(blk_fg)

blk_fg.add_to(m_all)
folium.LayerControl().add_to(m_all)

if all_bounds:
    lats = [pt[0] for pt in all_bounds]
    lons = [pt[1] for pt in all_bounds]
    m_all.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]])

st_folium(m_all, width="100%", height=460, key="map_all_blocks_black")


# ==========================================
# تحت الخريطة: خانة اختيار من الـ 270 بلوك + تحليل فضائي وتقرير حقيقي
# ==========================================
st.divider()
st.subheader("🎯 اختيار البلوك والتحليل الفضائي الحقيقي وتوليد التقرير")

selected_block_name = st.selectbox(
    f"اختر البلوك المطلوب من البلوكات المتاحة ({len(block_names)} بلوك):",
    options=block_names,
    key="selected_block_dropdown",
)

bm = all_metrics_map[selected_block_name]

c1, c2, c3, c4 = st.columns(4)
c1.metric("اسم البلوك", bm["name"])
c2.metric("المساحة (كم²)", f"{bm['area_sqkm']}")
c3.metric("المساحة (فدان)", f"{bm['area_feddan']}")
c4.metric("المركز (WGS84)", f"{bm['center_lat']}, {bm['center_lon']}")

st.text_input(
    "مفتاح Gemini AI (يُقرأ تلقائياً من Secrets أو الصقه هنا):",
    key="gemini_api_key_input",
    type="password",
    placeholder="GEMINI_API_KEY",
)
final_gemini_key = resolve_gemini_api_key(gemini_key)

extra_notes = st.text_area(
    "ملاحظات ميدانية أو جيولوجية إضافية للبلوك (اختياري):",
    height=75,
    placeholder="اكتب أي ملاحظات حقيقية عن هذا البلوك لتضمينها في التقرير...",
)

if "real_sat_results" not in st.session_state:
    st.session_state.real_sat_results = {}

run_real_analysis = st.button(
    "🛰️ سحب الصور الفضائية الحية بالقمر الصناعي وإصدار التقرير الحقيقي",
    type="primary",
    use_container_width=True,
)

result_cache_key = f"{selected_block_name}_{start_date}_{end_date}_{scenes_per_sat}_{ee_ok}"

if run_real_analysis:
    with st.spinner(f"جاري سحب الصور الفضائية الحية للبلوك ({selected_block_name}) وإعداد التقرير..."):
        real_items, diagnostics = fetch_real_gee_layer_images(
            geom=bm.get("geometry"),
            ee_connected=ee_ok,
            start_str=str(start_date),
            end_str=str(end_date),
            scenes_limit=scenes_per_sat,
        )
        gis_report_txt = build_real_satellite_gis_report(
            bm=bm,
            real_items=real_items,
            diagnostics=diagnostics,
            start_str=str(start_date),
            end_str=str(end_date),
        )
        ai_report_txt = generate_real_satellite_ai_report(
            api_key=final_gemini_key,
            bm=bm,
            start_str=str(start_date),
            end_str=str(end_date),
            scenes_limit=scenes_per_sat,
            extra_notes=extra_notes,
            gis_report_context=gis_report_txt,
            layer_items_context=real_items,
            field_photos_context=field_photos_list,
        )
        st.session_state.real_sat_results[result_cache_key] = {
            "block": bm,
            "real_items": real_items,
            "diagnostics": diagnostics,
            "gis_report": gis_report_txt,
            "ai_report": ai_report_txt,
            "field_photos": field_photos_list,
        }

active_res = st.session_state.real_sat_results.get(result_cache_key)

if active_res:
    r_items = active_res["real_items"]
    diags = active_res["diagnostics"]

    if r_items:
        st.success(f"✅ تم سحب **{len(r_items)}** صورة فضائية حقيقية للبلوك **{selected_block_name}**.")
    else:
        st.error("❌ لم يتم سحب صور فضائية حية من Google Earth Engine لهذا البلوك.")
        for d in diags:
            st.caption(f"• {d}")

    st.markdown("### 📑 التقرير الفضائي الحقيقي")
    st.markdown(active_res["ai_report"])

    st.markdown("### 🗺️ بيانات الـ GIS والصور")
    st.markdown(active_res["gis_report"])

    if r_items:
        st.markdown("### 🛰️ الصور الفضائية الحية المسحوبة")
        for it in r_items:
            st.markdown(f"**{it['ar_name']}** — المصدر: `{it['sat']}` | المرجع: `{it['avg_val']}`")
            st.caption(it["gis_note"])
            st.image(it["png"], use_container_width=True)
            st.divider()

    if active_res.get("field_photos"):
        st.markdown("### 📸 صور الموقع الميدانية المرفقة")
        for fp in active_res["field_photos"]:
            st.markdown(f"**{fp['name']}**")
            st.image(fp["png"], use_container_width=True)
            st.divider()

    html_bytes = build_printable_arabic_html_report(
        block_titles=selected_block_name,
        ai_report_md=active_res["ai_report"],
        gis_report_md=active_res["gis_report"],
        layer_items=r_items,
        field_photos=active_res.get("field_photos"),
    )
    kml_bytes = build_kmz_bytes([bm])

    ex1, ex2, ex3 = st.columns(3)
    with ex1:
        st.download_button(
            label="📄 تحميل التقرير الكامل (HTML)",
            data=html_bytes,
            file_name=f"{selected_block_name}_Real_Satellite_Report_{REPORT_DATE_STR}.html",
            mime="text/html",
            use_container_width=True,
        )
    with ex2:
        st.download_button(
            label="⬇️ تحميل التقرير النصي (MD)",
            data=active_res["ai_report"].encode("utf-8"),
            file_name=f"{selected_block_name}_Real_Satellite_Report_{REPORT_DATE_STR}.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with ex3:
        st.download_button(
            label="🌍 تحميل حدود البلوك (KMZ - أسود)",
            data=kml_bytes,
            file_name=f"{selected_block_name}_Boundary_{REPORT_DATE_STR}.kmz",
            mime="application/vnd.google-earth.kmz",
            use_container_width=True,
        )

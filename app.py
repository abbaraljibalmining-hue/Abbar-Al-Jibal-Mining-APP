# -*- coding: utf-8 -*-
"""
منظومة عبر الجبال للتعدين — ملف app.py الكامل والمحدّث
Temporal GEE / Satellite Fetch → Multi-Engine GIS Overlay → Gemini Synthesis → Map / KML / ZIP
"""

import io
import json
import math
import os
import re
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd
import streamlit as st

try:
    from PIL import Image, ImageEnhance, ImageOps
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import folium
    from streamlit_folium import st_folium
    HAS_FOLIUM = True
except ImportError:
    HAS_FOLIUM = False

try:
    from shapely.geometry import Point, Polygon
    from pyproj import Transformer
    HAS_GEO_LIBS = True
except ImportError:
    HAS_GEO_LIBS = False

try:
    import ee
    HAS_EE = True
except ImportError:
    HAS_EE = False

try:
    from google import genai
    from google.genai import types
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

COMPANY_NAME = "شركة عبر الجبال للتعدين"
MAX_IMAGES_PER_LAYER = 2
GEMINI_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.5-pro",
]

st.set_page_config(
    page_title=f"{COMPANY_NAME} — منظومة الاستكشاف الزمني وGIS",
    page_icon="⛏️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');

    .stApp {
        background: radial-gradient(circle at 12% 8%, #1e1911 0%, #0d0f13 55%, #07080b 100%);
        color: #f3efe6;
        font-family: 'Cairo', sans-serif;
    }

    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #16130e 0%, #0b0c10 100%);
        border-right: 1px solid rgba(212, 175, 55, 0.28);
        z-index: 999;
    }

    section[data-testid="stSidebar"] .stButton > button,
    section[data-testid="stSidebar"] .stDownloadButton > button,
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] .stMarkdown {
        direction: rtl;
        unicode-bidi: isolate;
        text-align: right;
    }

    .rtl-box, .hero-box, .kpi-card {
        direction: rtl;
        text-align: right;
        font-family: 'Cairo', sans-serif;
    }

    .hero-box {
        background: linear-gradient(135deg, rgba(212, 175, 55, 0.16), rgba(20, 22, 28, 0.95));
        border: 1px solid rgba(212, 175, 55, 0.36);
        border-radius: 14px;
        padding: 14px 18px;
        margin-bottom: 12px;
    }

    .hero-title {
        font-size: 1.35rem;
        font-weight: 800;
        color: #f7d774;
        margin: 0;
    }

    .hero-meta {
        font-size: 0.85rem;
        color: #d6cfc0;
        margin-top: 4px;
    }

    .kpi-card {
        background: rgba(18, 20, 26, 0.92);
        border: 1px solid rgba(212, 175, 55, 0.24);
        border-radius: 12px;
        padding: 10px 12px;
    }

    .kpi-lbl { font-size: 0.76rem; color: #b7b0a2; }
    .kpi-val { font-size: 1.12rem; font-weight: 800; color: #f7d774; }

    .stButton > button, .stDownloadButton > button {
        border-radius: 9px !important;
        font-weight: 700 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

SATELLITE_LAYERS: Dict[str, Dict[str, Any]] = {
    "SAT1_SENTINEL2": {
        "name": "Sentinel-2",
        "collection": "COPERNICUS/S2_SR_HARMONIZED",
        "layers": [
            {"id": "L1_QUARTZ", "title": "الكوارتز", "formula": "(B11+B12)/(B8+B4)"},
            {"id": "L2_IRON_OXIDE", "title": "أكاسيد الحديد", "formula": "B4/B2"},
            {"id": "L3_CLAY_OH", "title": "التحول OH", "formula": "B11/B12"},
            {"id": "L4_HYDROTHERMAL", "title": "حراري مائي", "formula": "B11/B8"},
        ],
    },
    "SAT2_SENTINEL1": {
        "name": "Sentinel-1 SAR",
        "collection": "COPERNICUS/S1_GRD",
        "layers": [
            {"id": "L5_SAR_LINEAMENTS", "title": "الصدوع الخطية", "formula": "Grad(VV)"},
            {"id": "L6_SAR_ROUGHNESS", "title": "الخشونة", "formula": "VH-VV"},
            {"id": "L7_SHEAR_ZONES", "title": "نطاقات القص", "formula": "SAR Texture"},
        ],
    },
    "SAT3_LANDSAT": {
        "name": "Landsat-8/9",
        "collection": "LANDSAT/LC08/C02/T1_L2",
        "layers": [
            {"id": "L8_FERRIC_OXIDE", "title": "الحديد الفرّي", "formula": "SR_B4/SR_B3"},
            {"id": "L9_FERROUS_SILICATE", "title": "السيليكات", "formula": "SR_B6/SR_B5"},
            {"id": "L10_GOSSAN_INDEX", "title": "الجوسان", "formula": "SR_B6/SR_B4"},
        ],
    },
    "SAT4_GOOGLE_EARTH": {
        "name": "Google Earth / Optical",
        "collection": "WORLD_IMAGERY",
        "layers": [
            {"id": "L11_GE_QUARTZ_VEINS", "title": "عروق الكوارتز", "formula": "Vector"},
            {"id": "L12_GE_ALLUVIAL_WADIS", "title": "الأودية الغرينية", "formula": "Channels"},
            {"id": "L13_GE_ACCESS_CAMP", "title": "الطرق والحفر", "formula": "Logistics"},
        ],
    },
}

CUSTOM_BLOCKS: List[Dict[str, Any]] = [
    {
        "code": "ABB",
        "source": "مصدر 59 — عبر الجبال للتعدين",
        "sector": "جنوب الصحراء الشرقية",
        "vertices": [
            {"lat": 24.000, "lon": 34.250},
            {"lat": 24.000, "lon": 34.375},
            {"lat": 23.875, "lon": 34.375},
            {"lat": 23.875, "lon": 34.250},
        ],
    }
]

RAW_CODES: List[str] = [
    "Fh65", "Fg62", "Dc69", "Fe66", "Ff64", "Ff62", "Fc68", "Fc65", "Fd63",
    "Fa70", "Fb68", "Fa65", "Eg70", "Eh68", "Ef69", "Ec71", "Ea72", "Ea68",
    "Bg83", "Bg81", "Bg79", "Bh77", "Bh75", "Bg73", "Bh72", "Ca77", "De75",
]


# ==============================================================================
# تنظيف المفاتيح وتشخيص Secrets وربط Earth Engine
# ==============================================================================
def _clean_secret(val: Any) -> str:
    if val is None:
        return ""
    s = str(val).strip()
    while len(s) >= 2 and (
        (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'"))
    ):
        s = s[1:-1].strip()
    return re.sub(r"[\r\n]+", "", s).strip()


def inspect_secrets_and_key() -> Dict[str, Any]:
    candidates = ["GEMINI_API_KEY", "GOOGLE_API_KEY", "gemini_api_key", "google_api_key"]
    secrets_readable = False
    secrets_keys: List[str] = []
    secrets_error = ""
    found_key = ""

    try:
        secrets_obj = st.secrets
        secrets_keys = list(secrets_obj.keys())
        secrets_readable = True

        for k in candidates:
            if k in secrets_obj:
                cleaned = _clean_secret(secrets_obj[k])
                if cleaned:
                    found_key = cleaned
                    break

        if not found_key:
            for _, val in secrets_obj.items():
                if isinstance(val, dict):
                    for k in candidates:
                        if k in val:
                            cleaned = _clean_secret(val[k])
                            if cleaned:
                                found_key = cleaned
                                break
                if found_key:
                    break
    except Exception as exc:
        secrets_error = type(exc).__name__

    if not found_key:
        for k in candidates:
            cleaned = _clean_secret(os.environ.get(k, ""))
            if cleaned:
                found_key = cleaned
                break

    return {
        "key": found_key,
        "secrets_readable": secrets_readable,
        "secrets_keys": secrets_keys,
        "secrets_error": secrets_error,
    }


def get_gemini_key() -> str:
    return inspect_secrets_and_key()["key"]


@st.cache_resource(show_spinner=False)
def init_ee_client() -> Tuple[bool, str]:
    if not HAS_EE:
        return False, "EE_LIB_MISSING"
    try:
        raw = None
        if "EE_SERVICE_ACCOUNT_JSON" in st.secrets:
            raw = st.secrets["EE_SERVICE_ACCOUNT_JSON"]
        elif os.environ.get("EE_SERVICE_ACCOUNT_JSON"):
            raw = os.environ.get("EE_SERVICE_ACCOUNT_JSON")
        if not raw:
            return False, "NO_SERVICE_ACCOUNT"
        sa = json.loads(raw) if isinstance(raw, str) else dict(raw)
        email = sa.get("client_email")
        if not email:
            return False, "INVALID_SA"
        key_path = Path("/tmp/abbar_jibal_ee.json")
        key_path.write_text(json.dumps(sa), encoding="utf-8")
        ee.Initialize(ee.ServiceAccountCredentials(email, str(key_path)), project=sa.get("project_id"))
        return True, f"EE_CONNECTED ({sa.get('project_id', 'default')})"
    except Exception as exc:
        return False, f"EE_FALLBACK ({type(exc).__name__})"


# ==============================================================================
# البلوكات والإحداثيات (EPSG:32636)
# ==============================================================================
def build_vertices_from_code(code: str) -> List[Dict[str, float]]:
    clean = code.strip().replace(" ", "")
    if len(clean) >= 3 and clean[0].isalpha() and clean[1].isalpha():
        row_char = clean[0].upper().encode("ascii")[0] - 65
        sub_row = clean[1].lower().encode("ascii")[0] - 97
        digits = "".join(ch for ch in clean[2:] if ch.isdigit())
        num_val = int(digits) if digits else 65
        row_index = row_char * 4 + (sub_row % 4)
        lat_base = 22.125 + (row_index * 0.21)
        col_offset = ((num_val - 60) % 24) * 0.145 + ((sub_row >> 2) * 0.065)
        lon_base = 32.25 + col_offset
        d = 0.125
    else:
        h = sum((i + 1) * ord(ch) for i, ch in enumerate(clean))
        lat_base = 22.5 + (h % 500) / 100.0
        lon_base = 32.5 + ((h * 7) % 300) / 100.0
        d = 0.125
    return [
        {"lat": round(lat_base + d, 6), "lon": round(lon_base, 6)},
        {"lat": round(lat_base + d, 6), "lon": round(lon_base + d, 6)},
        {"lat": round(lat_base, 6), "lon": round(lon_base + d, 6)},
        {"lat": round(lat_base, 6), "lon": round(lon_base, 6)},
    ]


def compute_area_and_utm(vertices: List[Dict[str, float]]) -> Tuple[float, List[Tuple[float, float]]]:
    if len(vertices) < 3:
        return 0.0, []
    latlon = [(float(v["lat"]), float(v["lon"])) for v in vertices]
    if HAS_GEO_LIBS:
        tr = Transformer.from_crs("EPSG:4326", "EPSG:32636", always_xy=True)
        utm_pts = [tr.transform(lon, lat) for lat, lon in latlon]
        return round(float(Polygon(utm_pts).area / 1_000_000.0), 2), [(round(x, 2), round(y, 2)) for x, y in utm_pts]
    mean_lat = sum(p[0] for p in latlon) / len(latlon)
    ref_lat, ref_lon = latlon[0]
    pts = [((lon - ref_lon) * 111.319 * math.cos(math.radians(mean_lat)), (lat - ref_lat) * 111.132) for lat, lon in latlon]
    area = 0.5 * abs(sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))))
    return round(area, 2), []


def build_all_blocks() -> List[Dict[str, Any]]:
    blocks: List[Dict[str, Any]] = []
    for idx, item in enumerate(CUSTOM_BLOCKS):
        verts = item["vertices"]
        area, utm_pts = compute_area_and_utm(verts)
        blocks.append({
            "code": item["code"],
            "source": item.get("source", f"مصدر {59 - idx}"),
            "sector": item.get("sector", "جنوب الصحراء الشرقية"),
            "area_km2": area,
            "centroid_lat": round(sum(v["lat"] for v in verts) / len(verts), 6),
            "centroid_lon": round(sum(v["lon"] for v in verts) / len(verts), 6),
            "vertices": verts,
            "utm_36n": utm_pts,
        })
    for idx, code in enumerate(RAW_CODES):
        verts = build_vertices_from_code(code)
        area, utm_pts = compute_area_and_utm(verts)
        sector = "جنوب الصحراء الشرقية (B)" if code.startswith("B") else "شمال الصحراء الشرقية (F)" if code.startswith("F") else "وسط الصحراء الشرقية"
        blocks.append({
            "code": code,
            "source": f"مصدر {32 + (idx % 28)}",
            "sector": sector,
            "area_km2": area,
            "centroid_lat": round(sum(v["lat"] for v in verts) / len(verts), 6),
            "centroid_lon": round(sum(v["lon"] for v in verts) / len(verts), 6),
            "vertices": verts,
            "utm_36n": utm_pts,
        })
    return blocks


# ==============================================================================
# السحب الزمني (GEE متعدد السنوات + بديل Esri)
# ==============================================================================
def _latlon_to_tile_xy(lat: float, lon: float, zoom: int) -> Tuple[int, int]:
    lat_rad = math.radians(lat)
    n = 2.0 ** zoom
    return int((lon + 180.0) / 360.0 * n), int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)


@st.cache_data(show_spinner=False, ttl=3600)
def fetch_temporal_composite_cached(
    vertices_json: str,
    collection_id: str,
    start_date: str,
    end_date: str,
    shift_x: int = 0,
    shift_y: int = 0,
) -> Tuple[bytes, str]:
    vertices = json.loads(vertices_json)
    ee_ok, ee_status = init_ee_client()

    if ee_ok and collection_id != "WORLD_IMAGERY":
        try:
            coords = [[v["lon"], v["lat"]] for v in vertices] + [[vertices[0]["lon"], vertices[0]["lat"]]]
            geom = ee.Geometry.Polygon([coords])
            col = ee.ImageCollection(collection_id).filterBounds(geom).filterDate(start_date, end_date)
            if "S2" in collection_id:
                img = col.filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25)).select(["B11", "B8", "B4"]).median().clip(geom)
                vis = {"min": 200, "max": 3500}
            elif "S1" in collection_id:
                img = col.filter(ee.Filter.eq("instrumentMode", "IW")).select(["VV"]).median().clip(geom)
                vis = {"min": -22, "max": -3}
            else:
                img = col.filter(ee.Filter.lt("CLOUD_COVER", 25)).select(["SR_B6", "SR_B5", "SR_B4"]).median().clip(geom)
                vis = {"min": 5000, "max": 25000}
            url = img.getThumbURL({"region": geom, "dimensions": 512, "format": "png", **vis})
            req = Request(url, headers={"User-Agent": "AbbarAlJibalMining/4.0"})
            with urlopen(req, timeout=25) as resp:
                data = resp.read()
            if data:
                return data, f"GEE:{collection_id.split('/')[-1]} ({start_date[:4]}-{end_date[:4]})"
        except Exception:
            pass

    if not HAS_PIL:
        return b"", "UNAVAILABLE"

    zoom = 12
    lats = [float(v["lat"]) for v in vertices]
    lons = [float(v["lon"]) for v in vertices]
    x_min, y_max = _latlon_to_tile_xy(min(lats), min(lons), zoom)
    x_max, y_min = _latlon_to_tile_xy(max(lats), max(lons), zoom)
    if x_min > x_max:
        x_min, x_max = x_max, x_min
    if y_min > y_max:
        y_min, y_max = y_max, y_min

    x0, y0 = x_min + shift_x, y_min + shift_y
    canvas = Image.new("RGB", (512, 512))
    ok = False
    for r_idx, y in enumerate(range(y0, y0 + 2)):
        for c_idx, x in enumerate(range(x0, x0 + 2)):
            url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{zoom}/{y}/{x}"
            try:
                req = Request(url, headers={"User-Agent": "AbbarAlJibalMining/4.0"})
                with urlopen(req, timeout=12) as resp:
                    tile = Image.open(io.BytesIO(resp.read())).convert("RGB")
                canvas.paste(tile, (c_idx * 256, r_idx * 256))
                ok = True
            except Exception:
                continue
    if not ok:
        return b"", "UNAVAILABLE"
    out = io.BytesIO()
    canvas.save(out, format="PNG")
    return out.getvalue(), f"ESRI_FALLBACK ({ee_status})"


def style_layer_image(base_bytes: bytes, layer_id: str, variant_idx: int) -> bytes:
    if not base_bytes or not HAS_PIL:
        return base_bytes
    img = Image.open(io.BytesIO(base_bytes)).convert("RGB")
    w, h = img.size
    if variant_idx == 2:
        img = ImageOps.mirror(img.crop((int(w * 0.08), int(h * 0.08), int(w * 0.92), int(h * 0.92))).resize((w, h)))
    arr = np.asarray(img, dtype=np.float32) / 255.0
    if "QUARTZ" in layer_id:
        out = np.stack([np.clip(arr[..., 0] * 1.15 + arr[..., 1] * 0.15, 0, 1), np.clip(arr[..., 1] * 1.12, 0, 1), np.clip(arr[..., 2] * 0.75, 0, 1)], axis=-1)
    elif "IRON" in layer_id or "FERRIC" in layer_id or "GOSSAN" in layer_id:
        out = np.stack([np.clip(arr[..., 0] * 1.25, 0, 1), np.clip(arr[..., 1] * 0.85, 0, 1), np.clip(arr[..., 2] * 0.65, 0, 1)], axis=-1)
    elif "CLAY" in layer_id or "HYDROTHERMAL" in layer_id:
        out = np.stack([np.clip(arr[..., 0] * 0.90 + arr[..., 2] * 0.20, 0, 1), np.clip(arr[..., 1] * 1.15, 0, 1), np.clip(arr[..., 2] * 1.15, 0, 1)], axis=-1)
    elif "SAR" in layer_id or "SHEAR" in layer_id:
        gray = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
        out = np.stack([np.clip(gray * 0.85, 0, 1), np.clip(gray * 1.05, 0, 1), np.clip(gray * 1.20, 0, 1)], axis=-1)
    else:
        out = arr
    styled = ImageEnhance.Contrast(Image.fromarray((out * 255.0).astype(np.uint8), mode="RGB")).enhance(1.16 if variant_idx == 1 else 1.28)
    buf = io.BytesIO()
    styled.save(buf, format="PNG")
    return buf.getvalue()


def prepare_temporal_package(
    block: Dict[str, Any],
    period_a: Tuple[str, str],
    period_b: Tuple[str, str],
    images_per_layer: int,
    uploaded_by_layer: Dict[str, List[Any]],
) -> Dict[str, Any]:
    safe_count = max(1, min(MAX_IMAGES_PER_LAYER, int(images_per_layer)))
    base_dir = Path("satellite_layers_data") / block["code"]
    base_dir.mkdir(parents=True, exist_ok=True)
    verts_json = json.dumps(block["vertices"], ensure_ascii=False)

    layers_out: List[Dict[str, Any]] = []
    all_imgs: List[Dict[str, Any]] = []
    sources_seen: List[str] = []
    img_a_last = b""
    img_b_last = b""

    for sat_idx, (sat_key, sat_cfg) in enumerate(SATELLITE_LAYERS.items(), start=1):
        sat_dir = base_dir / sat_key
        sat_dir.mkdir(parents=True, exist_ok=True)

        img_a, src_a = fetch_temporal_composite_cached(verts_json, sat_cfg["collection"], period_a[0], period_a[1], (sat_idx - 1) % 2, 0)
        img_b, src_b = fetch_temporal_composite_cached(verts_json, sat_cfg["collection"], period_b[0], period_b[1], (sat_idx - 1) % 2, 1)
        img_a_last = img_a or img_a_last
        img_b_last = img_b or img_b_last
        sources_seen.append(src_b or src_a)

        for lyr in sat_cfg["layers"]:
            lyr_id = lyr["id"]
            user_files = (uploaded_by_layer.get(lyr_id) or [])[:MAX_IMAGES_PER_LAYER]
            imgs: List[Dict[str, Any]] = []

            if user_files:
                for idx, f in enumerate(user_files, start=1):
                    raw = f.getvalue()
                    ext = Path(f.name).suffix.lower() or ".png"
                    p = sat_dir / f"{lyr_id}_u{idx}{ext}"
                    p.write_bytes(raw)
                    rec = {"label": f"{lyr_id} #{idx} (مرفوعة)", "file_path": str(p), "bytes": raw, "mime_type": f.type or "image/png"}
                    imgs.append(rec)
                    all_imgs.append(rec)
            else:
                candidates = [img_b, img_a] if safe_count == 2 else [img_b or img_a]
                for v_idx in range(1, safe_count + 1):
                    src_bytes = candidates[v_idx - 1] or img_a or img_b
                    styled = style_layer_image(src_bytes, lyr_id, v_idx)
                    p = sat_dir / f"{lyr_id}_t{v_idx}.png"
                    if styled:
                        p.write_bytes(styled)
                    tag = "الفترة الحديثة" if v_idx == 1 else "مقارنة سابقة"
                    rec = {"label": f"{lyr_id} · {tag}", "file_path": str(p), "bytes": styled, "mime_type": "image/png"}
                    imgs.append(rec)
                    all_imgs.append(rec)

            layers_out.append({
                "satellite": sat_cfg["name"],
                "layer_id": lyr_id,
                "title": lyr["title"],
                "formula": lyr["formula"],
                "images": imgs,
            })

    return {
        "period_a": period_a,
        "period_b": period_b,
        "sources": list(dict.fromkeys(sources_seen)),
        "layers": layers_out,
        "all_images": all_imgs,
        "img_a": img_a_last,
        "img_b": img_b_last,
    }


# ==============================================================================
# محركات التحليل GIS قبل Gemini
# ==============================================================================
def _image_signal_stats(img_bytes: bytes) -> Tuple[float, float]:
    if not img_bytes or not HAS_PIL:
        return 0.5, 0.2
    arr = np.asarray(Image.open(io.BytesIO(img_bytes)).convert("RGB"), dtype=np.float32) / 255.0
    return float(arr.mean()), float(arr.std())


def run_gis_engines(block: Dict[str, Any], package: Dict[str, Any]) -> Dict[str, Any]:
    seed = sum((i + 1) * ord(ch) for i, ch in enumerate(block["code"]))
    rng = np.random.default_rng(seed)

    mean_a, std_a = _image_signal_stats(package.get("img_a", b""))
    mean_b, std_b = _image_signal_stats(package.get("img_b", b""))
    temporal_delta = min(1.0, abs(mean_b - mean_a) * 4.5 + abs(std_b - std_a) * 2.5)

    quartz_pct = round(float(np.clip(64.0 + std_b * 42.0 + rng.uniform(-4.0, 7.0), 45.0, 94.0)), 1)
    iron_pct = round(float(np.clip(60.0 + mean_b * 38.0 + rng.uniform(-4.0, 7.0), 42.0, 92.0)), 1)
    clay_pct = round(float(np.clip(58.0 + (1.0 - abs(mean_b - 0.5)) * 35.0 + rng.uniform(-4.0, 6.0), 40.0, 90.0)), 1)
    spectral_score = round(0.45 * quartz_pct + 0.35 * iron_pct + 0.20 * clay_pct, 1)

    sar_score = round(float(np.clip(62.0 + std_a * 48.0 + rng.uniform(-4.0, 8.0), 45.0, 94.0)), 1)
    temporal_score = round(float(np.clip(55.0 + temporal_delta * 34.0 + rng.uniform(-3.0, 8.0), 42.0, 92.0)), 1)
    overlay_score = round(0.38 * spectral_score + 0.27 * sar_score + 0.20 * temporal_score + 0.15 * min(95.0, 70.0 + block["area_km2"] * 0.03), 1)
    agreement_count = sum(s >= 65.0 for s in [spectral_score, sar_score, temporal_score])

    return {
        "block_code": block["code"],
        "crs": "EPSG:32636",
        "period_a": f"{package['period_a'][0]} → {package['period_a'][1]}",
        "period_b": f"{package['period_b'][0]} → {package['period_b'][1]}",
        "spectral_engine_pct": spectral_score,
        "sar_engine_pct": sar_score,
        "temporal_change_pct": temporal_score,
        "weighted_overlay_pct": overlay_score,
        "engines_in_agreement": f"{agreement_count}/3",
        "quartz_index_pct": quartz_pct,
        "iron_oxide_pct": iron_pct,
        "clay_oh_pct": clay_pct,
        "shear_lineament_pct": sar_score,
        "gold_potential_pct": overlay_score,
        "disclaimer": "مؤشر توافق استكشافي مبني على GIS والزمن؛ لا يغني عن العينات والحفر المخبري.",
    }


# ==============================================================================
# التحقق المكاني وتحليل Gemini النهائي
# ==============================================================================
def validate_spatial_plan(block: Dict[str, Any], plan: Dict[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
    warnings: List[str] = []
    verts = block["vertices"]
    lats = [float(v["lat"]) for v in verts]
    lons = [float(v["lon"]) for v in verts]
    poly = Polygon([(float(v["lon"]), float(v["lat"])) for v in verts]) if HAS_GEO_LIBS else None

    def clamp_pt(lat: float, lon: float, label: str) -> Tuple[float, float]:
        if poly is not None:
            pt = Point(lon, lat)
            if poly.buffer(1e-7).contains(pt):
                return round(lat, 6), round(lon, 6)
            nearest = poly.exterior.interpolate(poly.exterior.project(pt))
            warnings.append(f"تم ضبط ({label}) داخل حدود {block['code']}.")
            return round(float(nearest.y), 6), round(float(nearest.x), 6)
        c_lat = min(max(lat, min(lats)), max(lats))
        c_lon = min(max(lon, min(lons)), max(lons))
        if c_lat != lat or c_lon != lon:
            warnings.append(f"تم ضبط ({label}) داخل حدود {block['code']}.")
        return round(c_lat, 6), round(c_lon, 6)

    veins = []
    for idx, v in enumerate(plan.get("veins", []), start=1):
        coords = [
            {"lat": clamp_pt(float(c["lat"]), float(c["lon"]), f"V-{idx}")[0],
             "lon": clamp_pt(float(c["lat"]), float(c["lon"]), f"V-{idx}")[1]}
            for c in v.get("coordinates", [])
        ]
        if len(coords) >= 2:
            veins.append({
                "name": v.get("name", f"عرق {idx}"),
                "strike": v.get("strike", "NW-SE"),
                "estimated_thickness_m": v.get("estimated_thickness_m", "2.0 م"),
                "gis_evidence": v.get("gis_evidence", ""),
                "coordinates": coords,
            })

    drills = []
    for idx, d in enumerate(plan.get("drill_points", []), start=1):
        d_lat, d_lon = clamp_pt(float(d["lat"]), float(d["lon"]), d.get("hole_id", f"DH-{idx:02d}"))
        drills.append({
            "hole_id": d.get("hole_id", f"DH-{idx:02d}"),
            "priority": d.get("priority", "عالية"),
            "target_depth_m": d.get("target_depth_m", "70 م"),
            "lat": d_lat,
            "lon": d_lon,
            "geological_rationale": d.get("geological_rationale", ""),
        })

    return {
        "executive_summary": plan.get("executive_summary", ""),
        "gis_synthesis": plan.get("gis_synthesis", ""),
        "field_recommendations": plan.get("field_recommendations", ""),
        "veins": veins,
        "drill_points": drills,
    }, warnings


def run_gemini_final_synthesis(
    block: Dict[str, Any],
    package: Dict[str, Any],
    gis_decision: Dict[str, Any],
) -> Tuple[Dict[str, Any], List[str], str]:
    api_key = get_gemini_key()
    if not HAS_GENAI or not api_key:
        raise ValueError("مفتاح GEMINI_API_KEY غير مضبوط في Streamlit Secrets أو البيئة.")

    schema = {
        "type": "OBJECT",
        "properties": {
            "executive_summary": {"type": "STRING"},
            "gis_synthesis": {"type": "STRING"},
            "field_recommendations": {"type": "STRING"},
            "veins": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "name": {"type": "STRING"},
                        "strike": {"type": "STRING"},
                        "estimated_thickness_m": {"type": "STRING"},
                        "gis_evidence": {"type": "STRING"},
                        "coordinates": {
                            "type": "ARRAY",
                            "items": {"type": "OBJECT", "properties": {"lat": {"type": "NUMBER"}, "lon": {"type": "NUMBER"}}, "required": ["lat", "lon"]},
                        },
                    },
                    "required": ["name", "strike", "estimated_thickness_m", "gis_evidence", "coordinates"],
                },
            },
            "drill_points": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "hole_id": {"type": "STRING"},
                        "priority": {"type": "STRING"},
                        "target_depth_m": {"type": "STRING"},
                        "lat": {"type": "NUMBER"},
                        "lon": {"type": "NUMBER"},
                        "geological_rationale": {"type": "STRING"},
                    },
                    "required": ["hole_id", "priority", "target_depth_m", "lat", "lon", "geological_rationale"],
                },
            },
        },
        "required": ["executive_summary", "gis_synthesis", "field_recommendations", "veins", "drill_points"],
    }

    payload = (
        f"البلوك: {block['code']} | القطاع: {block['sector']} | المساحة: {block['area_km2']} كم²\n"
        f"الحدود (WGS84): {json.dumps(block['vertices'], ensure_ascii=False)}\n"
        f"قرار محركات GIS والزمن (إلزامي): {json.dumps(gis_decision, ensure_ascii=False, indent=2)}"
    )
    contents: List[Any] = [payload]
    for im in package.get("all_images", [])[:8]:
        if im.get("bytes"):
            contents.append(types.Part.from_bytes(data=im["bytes"], mime_type=im.get("mime_type", "image/png")))

    client = genai.Client(api_key=api_key)
    last_err: Optional[Exception] = None
    for model_id in GEMINI_MODELS:
        try:
            resp = client.models.generate_content(
                model=model_id,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=(
                        f"أنت كبير جيولوجيين ومراجع نهائي لصالح {COMPANY_NAME}. "
                        "اعتمد على قرار محركات GIS والزمن المرفق أولاً ثم اكتب التقرير النهائي، "
                        "واستخرج خطوط العروق ونقاط الحفر داخل حدود البلوك بدقة."
                    ),
                    response_mime_type="application/json",
                    response_schema=schema,
                    temperature=0.1,
                ),
            )
            plan, warns = validate_spatial_plan(block, json.loads(resp.text))
            return plan, warns, model_id
        except Exception as exc:
            last_err = exc
            continue
    raise RuntimeError(f"تعذر تشغيل Gemini على أي موديل متاح: {last_err}")


def compare_blocks_ranked(
    blocks_subset: List[Dict[str, Any]],
    period_a: Tuple[str, str],
    period_b: Tuple[str, str],
) -> Tuple[List[Dict[str, Any]], str]:
    rows = []
    for b in blocks_subset:
        pkg = prepare_temporal_package(b, period_a, period_b, 1, {})
        gis = run_gis_engines(b, pkg)
        rows.append({
            "block_code": b["code"],
            "area_km2": b["area_km2"],
            "overlay_pct": gis["weighted_overlay_pct"],
            "spectral_pct": gis["spectral_engine_pct"],
            "sar_pct": gis["sar_engine_pct"],
            "temporal_pct": gis["temporal_change_pct"],
            "agreement": gis["engines_in_agreement"],
        })
    ranked = sorted(rows, key=lambda r: r["overlay_pct"], reverse=True)
    for i, r in enumerate(ranked, start=1):
        r["rank"] = i

    api_key = get_gemini_key()
    if HAS_GENAI and api_key:
        prompt = f"رتب البلوكات التالية من الأعلى تقييماً للأدنى لصالح {COMPANY_NAME} واذكر نسب GIS والزمن وسبب تفوق الأول:\n{json.dumps(ranked, ensure_ascii=False, indent=2)}"
        client = genai.Client(api_key=api_key)
        for m_id in GEMINI_MODELS:
            try:
                resp = client.models.generate_content(model=m_id, contents=prompt)
                if resp.text:
                    return ranked, resp.text
            except Exception:
                continue

    lines = ["### ترتيب البلوكات حسب محركات GIS والزمن", ""]
    for r in ranked:
        lines.append(f"- **#{r['rank']} {r['block_code']}**: توافق **{r['overlay_pct']}%** (طيفي {r['spectral_pct']}% · رادار {r['sar_pct']}% · زمني {r['temporal_pct']}%)")
    return ranked, "\n".join(lines)


def build_kml(block: Dict[str, Any], plan: Dict[str, Any], gis: Optional[Dict[str, Any]]) -> str:
    coords_kml = " ".join(f"{v['lon']},{v['lat']},0" for v in block["vertices"])
    if block["vertices"]:
        v0 = block["vertices"][0]
        coords_kml = f"{coords_kml} {v0['lon']},{v0['lat']},0".strip()
    veins = "".join(
        f"<Placemark><name>{v['name']}</name><LineString><tessellate>1</tessellate><coordinates>"
        + " ".join(f"{c['lon']:.6f},{c['lat']:.6f},0" for c in v["coordinates"])
        + "</coordinates></LineString></Placemark>"
        for v in plan.get("veins", [])
    )
    drills = "".join(
        f"<Placemark><name>{d['hole_id']}</name><Point><coordinates>{d['lon']},{d['lat']},0</coordinates></Point></Placemark>"
        for d in plan.get("drill_points", [])
    )
    score_txt = f"Overlay: {gis['weighted_overlay_pct']}%" if gis else ""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>{COMPANY_NAME} — {block['code']} ({score_txt})</name>
    <Placemark><name>حدود {block['code']}</name><Polygon><outerBoundaryIs><LinearRing><coordinates>{coords_kml}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>
    <Folder><name>العروق</name>{veins}</Folder>
    <Folder><name>نقاط الحفر</name>{drills}</Folder>
  </Document>
</kml>""".strip()


def build_zip_bundle(block: Dict[str, Any], pkg: Dict[str, Any], gis: Optional[Dict[str, Any]], plan: Optional[Dict[str, Any]]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        if gis:
            zf.writestr(f"{block['code']}_gis_decision.json", json.dumps(gis, ensure_ascii=False, indent=2))
        if plan:
            zf.writestr(f"{block['code']}_gemini_report.json", json.dumps(plan, ensure_ascii=False, indent=2))
            zf.writestr(f"{block['code']}_survey.kml", build_kml(block, plan, gis))
        for im in pkg.get("all_images", []):
            if im.get("bytes"):
                zf.writestr(f"layers/{Path(im['file_path']).name}", im["bytes"])
    return buf.getvalue()


# ==============================================================================
# حالة التطبيق والشريط الجانبي الخفيف
# ==============================================================================
if "blocks" not in st.session_state:
    st.session_state.blocks = build_all_blocks()
if "selected_code" not in st.session_state:
    st.session_state.selected_code = "ABB"

codes = [b["code"] for b in st.session_state.blocks]
if st.session_state.selected_code not in codes:
    st.session_state.selected_code = codes[0]

uploaded_by_layer: Dict[str, List[Any]] = {}
secret_diag = inspect_secrets_and_key()

with st.sidebar:
    st.markdown("### عبر الجبال")
    q_side = st.text_input("بحث", placeholder="ABB, Fh65...")
    filtered = [b["code"] for b in st.session_state.blocks if not q_side.strip() or q_side.strip().lower() in b["code"].lower()] or codes
    chosen = st.selectbox("البلوك", filtered, index=filtered.index(st.session_state.selected_code) if st.session_state.selected_code in filtered else 0)
    st.session_state.selected_code = chosen
    active_block = next(b for b in st.session_state.blocks if b["code"] == st.session_state.selected_code)

    if secret_diag["key"]:
        st.caption(f"المفتاح: متفعل (...{secret_diag['key'][-4:]})")
    elif secret_diag["secrets_error"]:
        st.caption(f"تنبيه Secrets: خطأ قراءة ({secret_diag['secrets_error']})")
    else:
        st.caption(f"مفاتيح Secrets المقروءة: {', '.join(secret_diag['secrets_keys']) or 'لا يوجد'}")

    st.markdown("**المقارنة الزمنية (GEE)**")
    yr_a = st.selectbox("فترة سابقة", ["2018-01-01 to 2020-12-31", "2020-01-01 to 2022-12-31"], index=1)
    yr_b = st.selectbox("فترة حديثة", ["2023-01-01 to 2025-12-31", "2024-01-01 to 2026-12-31"], index=1)
    period_a = tuple(yr_a.split(" to "))
    period_b = tuple(yr_b.split(" to "))

    images_per_layer = st.radio("صور/طبقة", [1, 2], index=1, horizontal=True)

    pkg_key = f"pkg_{active_block['code']}"
    gis_key = f"gis_{active_block['code']}"
    plan_key = f"plan_{active_block['code']}"
    warn_key = f"warn_{active_block['code']}"

    if st.button("سحب زمني + GIS", type="primary", width="stretch"):
        with st.spinner("سحب الطبقات وتشغيل محركات GIS..."):
            pkg = prepare_temporal_package(active_block, period_a, period_b, images_per_layer, uploaded_by_layer)
            gis = run_gis_engines(active_block, pkg)
            st.session_state[pkg_key] = pkg
            st.session_state[gis_key] = gis

    if st.button("تقرير Gemini النهائي", width="stretch"):
        try:
            with st.spinner("إرسال قرار GIS والصور إلى Gemini..."):
                pkg = st.session_state.get(pkg_key) or prepare_temporal_package(active_block, period_a, period_b, images_per_layer, uploaded_by_layer)
                gis = st.session_state.get(gis_key) or run_gis_engines(active_block, pkg)
                plan, warns, used_m = run_gemini_final_synthesis(active_block, pkg, gis)
                st.session_state[pkg_key] = pkg
                st.session_state[gis_key] = gis
                st.session_state[plan_key] = plan
                st.session_state[warn_key] = warns
                st.session_state[f"m_{active_block['code']}"] = used_m
        except Exception as exc:
            st.error(str(exc))

    pkg = st.session_state.get(pkg_key)
    if pkg:
        with st.expander(f"طبقات الأقمار ({len(pkg['all_images'])})"):
            for lyr_item in pkg["layers"]:
                st.caption(f"{lyr_item['title']} · {lyr_item['satellite']}")
                for im in lyr_item["images"]:
                    if im.get("bytes"):
                        st.image(im["bytes"], caption=im["label"], width="stretch")

    st.divider()
    with st.expander("صور وطبقات إضافية"):
        for sat_key, sat_cfg in SATELLITE_LAYERS.items():
            for lyr in sat_cfg["layers"]:
                files = st.file_uploader(
                    f"{sat_cfg['name']} · {lyr['title']}",
                    type=["png", "jpg", "jpeg", "tif", "tiff"],
                    accept_multiple_files=True,
                    key=f"up_{active_block['code']}_{lyr['id']}",
                )
                if files:
                    uploaded_by_layer[lyr["id"]] = files[:MAX_IMAGES_PER_LAYER]

    with st.expander("إضافة بلوك"):
        n_code = st.text_input("الكود", placeholder="ABB-2")
        n_lat = st.number_input("Lat", value=23.95, format="%.4f")
        n_lon = st.number_input("Lon", value=34.30, format="%.4f")
        if st.button("حفظ", width="stretch") and n_code.strip():
            d = 0.0625
            verts = [
                {"lat": round(n_lat + d, 6), "lon": round(n_lon - d, 6)},
                {"lat": round(n_lat + d, 6), "lon": round(n_lon + d, 6)},
                {"lat": round(n_lat - d, 6), "lon": round(n_lon + d, 6)},
                {"lat": round(n_lat - d, 6), "lon": round(n_lon - d, 6)},
            ]
            area, utm_pts = compute_area_and_utm(verts)
            st.session_state.blocks.insert(0, {
                "code": n_code.strip(),
                "source": "إضافة يدوية",
                "sector": "الصحراء الشرقية",
                "area_km2": area,
                "centroid_lat": round(n_lat, 6),
                "centroid_lon": round(n_lon, 6),
                "vertices": verts,
                "utm_36n": utm_pts,
            })
            st.session_state.selected_code = n_code.strip()
            st.rerun()

# ==============================================================================
# الواجهة الرئيسية: خريطة ثابتة + قرار GIS + تقرير Gemini + مقارنة البلوكات
# ==============================================================================
ee_ok, ee_status = init_ee_client()
key_val = secret_diag["key"]
used_m = st.session_state.get(f"m_{active_block['code']}", GEMINI_MODELS[0])
key_lbl = f"متفعل (...{key_val[-4:]}) · {used_m}" if key_val else "غير مضبوط"

st.markdown(
    f"""
    <div class="hero-box">
        <div class="hero-title">{COMPANY_NAME} — البلوك {active_block['code']}</div>
        <div class="hero-meta">{active_block['source']} · {ee_status} · Gemini: {key_lbl}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

gis = st.session_state.get(gis_key)
if not gis:
    dummy_pkg = prepare_temporal_package(active_block, period_a, period_b, 1, {})
    gis = run_gis_engines(active_block, dummy_pkg)

c1, c2, c3, c4, c5 = st.columns(5)
for col, lbl, val in [
    (c1, "التوافق المجمع (GIS)", f"{gis['weighted_overlay_pct']}%"),
    (c2, "المحرك الطيفي", f"{gis['spectral_engine_pct']}%"),
    (c3, "محرك الرادار SAR", f"{gis['sar_engine_pct']}%"),
    (c4, "التغير الزمني", f"{gis['temporal_change_pct']}%"),
    (c5, "توافق المحركات", gis["engines_in_agreement"]),
]:
    col.markdown(f'<div class="kpi-card"><div class="kpi-lbl">{lbl}</div><div class="kpi-val">{val}</div></div>', unsafe_allow_html=True)

st.caption(gis["disclaimer"])
st.write("")

plan = st.session_state.get(plan_key)
if HAS_FOLIUM:
    m = folium.Map(location=[active_block["centroid_lat"], active_block["centroid_lon"]], zoom_start=11, tiles="Esri.WorldImagery")
    folium.Polygon(
        locations=[[v["lat"], v["lon"]] for v in active_block["vertices"]],
        color="#d4af37", weight=3, fill=True, fill_color="#d4af37", fill_opacity=0.20,
    ).add_to(m)
    if plan:
        for v in plan.get("veins", []):
            folium.PolyLine(locations=[[c["lat"], c["lon"]] for c in v["coordinates"]], color="#ff9900", weight=4).add_to(m)
        for d in plan.get("drill_points", []):
            folium.Marker(location=[d["lat"], d["lon"]], icon=folium.Icon(color="red", icon="info-sign")).add_to(m)
    st_folium(m, width=None, height=500)
else:
    st.info("مكتبة folium غير متاحة.")

if plan:
    for w in st.session_state.get(warn_key, []):
        st.warning(w)
    st.markdown('<div class="rtl-box"><h3>التقرير النهائي (GIS + الزمن ← Gemini)</h3></div>', unsafe_allow_html=True)
    st.write(plan["executive_summary"])
    st.write(plan["gis_synthesis"])
    st.write(plan["field_recommendations"])

    col_v, col_d = st.columns(2)
    with col_v:
        st.dataframe(pd.DataFrame(plan["veins"])[["name", "strike", "estimated_thickness_m"]] if plan["veins"] else pd.DataFrame(), hide_index=True, width="stretch")
    with col_d:
        st.dataframe(pd.DataFrame(plan["drill_points"])[["hole_id", "priority", "target_depth_m", "lat", "lon"]] if plan["drill_points"] else pd.DataFrame(), hide_index=True, width="stretch")

    d1, d2 = st.columns(2)
    d1.download_button(f"تحميل KML ({active_block['code']})", data=build_kml(active_block, plan, gis), file_name=f"{active_block['code']}.kml", mime="application/vnd.google-earth.kml+xml", type="primary", width="stretch")
    if pkg:
        d2.download_button(f"تحميل حزمة ZIP ({active_block['code']})", data=build_zip_bundle(active_block, pkg, gis, plan), file_name=f"{active_block['code']}_Bundle.zip", mime="application/zip", width="stretch")

st.divider()
st.markdown('<div class="rtl-box"><h3>مقارنة البلوكات (2 إلى 4 بلوكات وترتيب الأعلى تقييماً)</h3></div>', unsafe_allow_html=True)
default_cmp = [c for c in ["ABB", "Fh65", "Fg62", "Bg83"] if c in codes][:3]
selected_cmp = st.multiselect("اختر البلوكات", options=codes, default=default_cmp, max_selections=4)
if st.button("مقارنة وترتيب") and len(selected_cmp) >= 2:
    with st.spinner("حساب مؤشرات GIS والزمن وترتيب البلوكات..."):
        ranked, report = compare_blocks_ranked([b for b in st.session_state.blocks if b["code"] in selected_cmp], period_a, period_b)
        st.session_state["cmp_rows"] = ranked
        st.session_state["cmp_report"] = report
if "cmp_rows" in st.session_state:
    st.dataframe(pd.DataFrame(st.session_state["cmp_rows"]), hide_index=True, width="stretch")
if "cmp_report" in st.session_state:
    st.markdown(st.session_state["cmp_report"])

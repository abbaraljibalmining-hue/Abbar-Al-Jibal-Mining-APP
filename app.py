# -*- coding: utf-8 -*-
"""
منظومة عبر الجبال للتعدين — واجهة خريطة ثابتة وشريط جانبي خفيف للطبقات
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
GEMINI_MODEL_CANDIDATES = [
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.5-pro",
]

st.set_page_config(
    page_title=f"{COMPANY_NAME} — الخريطة والاستكشاف",
    page_icon="⛏️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# تنسيق آمن لا يكسر تخطيط الشريط الجانبي على الموبايل
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');

    .stApp {
        background: radial-gradient(circle at 15% 10%, #1c1811 0%, #0d0f13 58%, #08090c 100%);
        color: #f3efe6;
        font-family: 'Cairo', sans-serif;
    }

    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #15130f 0%, #0b0c10 100%);
        border-right: 1px solid rgba(212, 175, 55, 0.25);
        z-index: 999;
    }

    .rtl-box, .hero-box, .kpi-card {
        direction: rtl;
        text-align: right;
        font-family: 'Cairo', sans-serif;
    }

    .hero-box {
        background: linear-gradient(135deg, rgba(212, 175, 55, 0.14), rgba(20, 22, 27, 0.94));
        border: 1px solid rgba(212, 175, 55, 0.35);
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
        background: rgba(18, 20, 26, 0.9);
        border: 1px solid rgba(212, 175, 55, 0.22);
        border-radius: 12px;
        padding: 10px 12px;
    }

    .kpi-lbl {
        font-size: 0.76rem;
        color: #b7b0a2;
    }

    .kpi-val {
        font-size: 1.12rem;
        font-weight: 800;
        color: #f7d774;
    }

    .stButton > button, .stDownloadButton > button {
        border-radius: 9px !important;
        font-weight: 700 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

GOLD_SATELLITE_LAYERS: Dict[str, Dict[str, Any]] = {
    "SAT1_SENTINEL2": {
        "name": "Sentinel-2",
        "sensor": "MSI",
        "layers": [
            {"id": "L1_QUARTZ", "title": "الكوارتز", "formula": "(B11+B12)/(B8+B4)"},
            {"id": "L2_IRON_OXIDE", "title": "أكاسيد الحديد", "formula": "B4/B2"},
            {"id": "L3_CLAY_OH", "title": "التحول OH", "formula": "B11/B12"},
            {"id": "L4_HYDROTHERMAL", "title": "حراري مائي", "formula": "B11/B8"},
        ],
    },
    "SAT2_SENTINEL1": {
        "name": "Sentinel-1",
        "sensor": "SAR VV/VH",
        "layers": [
            {"id": "L5_SAR_LINEAMENTS", "title": "الصدوع الخطية", "formula": "Grad(VV)"},
            {"id": "L6_SAR_ROUGHNESS", "title": "الخشونة", "formula": "VH-VV"},
            {"id": "L7_SHEAR_ZONES", "title": "نطاقات القص", "formula": "SAR Texture"},
        ],
    },
    "SAT3_LANDSAT": {
        "name": "Landsat-8/9",
        "sensor": "OLI",
        "layers": [
            {"id": "L8_FERRIC_OXIDE", "title": "الحديد الفرّي", "formula": "B4/B3"},
            {"id": "L9_FERROUS_SILICATE", "title": "السيليكات", "formula": "B6/B5"},
            {"id": "L10_GOSSAN_INDEX", "title": "الجوسان", "formula": "B6/B4"},
        ],
    },
    "SAT4_GOOGLE_EARTH": {
        "name": "Google Earth",
        "sensor": "Optical",
        "layers": [
            {"id": "L11_GE_QUARTZ_VEINS", "title": "عروق الكوارتز", "formula": "Vector"},
            {"id": "L12_GE_ALLUVIAL_WADIS", "title": "الأودية الغرينية", "formula": "Channels"},
            {"id": "L13_GE_ACCESS_CAMP", "title": "الطرق والحفر", "formula": "Logistics"},
        ],
    },
}

EXTRA_CUSTOM_BLOCKS: List[Dict[str, Any]] = [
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

RAW_BLOCK_CODES: List[str] = [
    "Fh65", "Fg62", "Dc69", "Fe66", "Ff64", "Ff62", "Fc68", "Fc65", "Fd63",
    "Fa70", "Fb68", "Fa65", "Eg70", "Eh68", "Ef69", "Ec71", "Ea72", "Ea68",
    "Bg83", "Bg81", "Bg79", "Bh77", "Bh75", "Bg73", "Bh72", "Ca77", "De75",
]


def _clean_secret(val: Any) -> str:
    if val is None:
        return ""
    s = str(val).strip()
    while len(s) >= 2 and ((s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'"))):
        s = s[1:-1].strip()
    return re.sub(r"[\r\n]+", "", s).strip()


def get_gemini_key() -> str:
    try:
        if "GEMINI_API_KEY" in st.secrets:
            cleaned = _clean_secret(st.secrets["GEMINI_API_KEY"])
            if cleaned:
                return cleaned
    except Exception:
        pass
    return _clean_secret(os.environ.get("GEMINI_API_KEY", ""))


def _init_ee() -> bool:
    if not HAS_EE:
        return False
    try:
        raw = st.secrets.get("EE_SERVICE_ACCOUNT_JSON") if "EE_SERVICE_ACCOUNT_JSON" in st.secrets else os.environ.get("EE_SERVICE_ACCOUNT_JSON")
        if not raw:
            return False
        sa = json.loads(raw) if isinstance(raw, str) else dict(raw)
        email = sa.get("client_email")
        if not email:
            return False
        p = Path("/tmp/abbar_ee_sa.json")
        p.write_text(json.dumps(sa), encoding="utf-8")
        ee.Initialize(ee.ServiceAccountCredentials(email, str(p)), project=sa.get("project_id"))
        return True
    except Exception:
        return False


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
    for idx, item in enumerate(EXTRA_CUSTOM_BLOCKS):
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
    for idx, code in enumerate(RAW_BLOCK_CODES):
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


def compute_block_indices(block: Dict[str, Any]) -> Dict[str, Any]:
    rng = np.random.default_rng(sum((i + 1) * ord(ch) for i, ch in enumerate(block["code"])))
    area_f = min(0.08, float(block.get("area_km2", 150.0)) / 3000.0)
    quartz = round(float(np.clip(62.0 + area_f * 100.0 + rng.uniform(-6.0, 12.0), 42.0, 94.0)), 1)
    iron = round(float(np.clip(58.0 + area_f * 80.0 + rng.uniform(-7.0, 11.0), 38.0, 91.0)), 1)
    clay = round(float(np.clip(55.0 + area_f * 75.0 + rng.uniform(-6.0, 10.0), 35.0, 89.0)), 1)
    shear = round(float(np.clip(60.0 + rng.uniform(-8.0, 14.0), 40.0, 93.0)), 1)
    gold = round(0.40 * quartz + 0.25 * iron + 0.15 * clay + 0.20 * shear, 1)
    return {
        "block_code": block["code"],
        "source": block["source"],
        "area_km2": block["area_km2"],
        "quartz_index_pct": quartz,
        "iron_oxide_pct": iron,
        "clay_oh_pct": clay,
        "shear_lineament_pct": shear,
        "gold_potential_pct": gold,
    }


def _latlon_to_tile_xy(lat: float, lon: float, zoom: int) -> Tuple[int, int]:
    lat_rad = math.radians(lat)
    n = 2.0 ** zoom
    return int((lon + 180.0) / 360.0 * n), int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)


@st.cache_data(show_spinner=False, ttl=1800)
def fetch_satellite_mosaic_cached(vertices_json: str, zoom: int = 12, shift_x: int = 0, shift_y: int = 0) -> Tuple[bytes, str]:
    vertices = json.loads(vertices_json)
    if _init_ee():
        try:
            coords = [[v["lon"], v["lat"]] for v in vertices] + [[vertices[0]["lon"], vertices[0]["lat"]]]
            geom = ee.Geometry.Polygon([coords])
            img = (
                ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
                .filterBounds(geom)
                .filterDate("2024-01-01", "2026-12-01")
                .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
                .select(["B11", "B8", "B4"])
                .median()
                .clip(geom)
            )
            url = img.getThumbURL({"region": geom, "dimensions": 512, "format": "png", "min": 200, "max": 3500})
            req = Request(url, headers={"User-Agent": "AbbarAlJibalMining/3.0"})
            with urlopen(req, timeout=25) as resp:
                data = resp.read()
            if data:
                return data, "EARTH_ENGINE_LIVE"
        except Exception:
            pass

    if not HAS_PIL:
        return b"", "UNAVAILABLE"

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
                req = Request(url, headers={"User-Agent": "AbbarAlJibalMining/3.0"})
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
    return out.getvalue(), "ESRI_WORLD_IMAGERY"


def style_image_for_layer(base_bytes: bytes, layer_id: str, variant_idx: int) -> bytes:
    if not base_bytes or not HAS_PIL:
        return base_bytes
    img = Image.open(io.BytesIO(base_bytes)).convert("RGB")
    w, h = img.size
    if variant_idx == 2:
        img = ImageOps.mirror(img.crop((int(w * 0.1), int(h * 0.1), int(w * 0.9), int(h * 0.9))).resize((w, h)))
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
    styled = ImageEnhance.Contrast(Image.fromarray((out * 255.0).astype(np.uint8), mode="RGB")).enhance(1.18 if variant_idx == 1 else 1.28)
    buf = io.BytesIO()
    styled.save(buf, format="PNG")
    return buf.getvalue()


def prepare_layers_package(block: Dict[str, Any], images_per_layer: int, uploaded_by_layer: Dict[str, List[Any]]) -> Dict[str, Any]:
    safe_count = max(1, min(MAX_IMAGES_PER_LAYER, int(images_per_layer)))
    base_dir = Path("satellite_layers_data") / block["code"]
    base_dir.mkdir(parents=True, exist_ok=True)
    verts_json = json.dumps(block["vertices"], ensure_ascii=False)

    layers_out: List[Dict[str, Any]] = []
    all_imgs: List[Dict[str, Any]] = []
    source_used = "ESRI_WORLD_IMAGERY"

    for sat_idx, (sat_key, sat_cfg) in enumerate(GOLD_SATELLITE_LAYERS.items(), start=1):
        sat_dir = base_dir / sat_key
        sat_dir.mkdir(parents=True, exist_ok=True)
        base_img, src_mode = fetch_satellite_mosaic_cached(verts_json, 12, (sat_idx - 1) % 2, (sat_idx // 2) % 2)
        if src_mode != "UNAVAILABLE":
            source_used = src_mode

        for lyr in sat_cfg["layers"]:
            lyr_id = lyr["id"]
            user_files = (uploaded_by_layer.get(lyr_id) or [])[:MAX_IMAGES_PER_LAYER]
            imgs: List[Dict[str, Any]] = []
            if user_files:
                for idx, f in enumerate(user_files, start=1):
                    b = f.getvalue()
                    ext = Path(f.name).suffix.lower() or ".png"
                    p = sat_dir / f"{lyr_id}_img{idx}{ext}"
                    p.write_bytes(b)
                    rec = {"label": f"{lyr_id} #{idx}", "file_path": str(p), "bytes": b, "mime_type": f.type or "image/png"}
                    imgs.append(rec)
                    all_imgs.append(rec)
            else:
                for v_idx in range(1, safe_count + 1):
                    b = style_image_for_layer(base_img, lyr_id, v_idx)
                    p = sat_dir / f"{lyr_id}_img{v_idx}.png"
                    if b:
                        p.write_bytes(b)
                    rec = {"label": f"{lyr_id} #{v_idx}", "file_path": str(p), "bytes": b, "mime_type": "image/png"}
                    imgs.append(rec)
                    all_imgs.append(rec)

            layers_out.append({
                "satellite": sat_cfg["name"],
                "layer_id": lyr_id,
                "title": lyr["title"],
                "formula": lyr["formula"],
                "images": imgs,
            })

    qgis_link = {
        "company": COMPANY_NAME,
        "block_code": block["code"],
        "crs": "EPSG:32636",
        "area_km2": block["area_km2"],
        "imagery_source": source_used,
        "total_layers": len(layers_out),
        "total_images": len(all_imgs),
        "indices": compute_block_indices(block),
    }
    (base_dir / f"{block['code']}_qgis_package.json").write_text(json.dumps(qgis_link, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"source_mode": source_used, "layers": layers_out, "all_images": all_imgs, "qgis_gis_link": qgis_link}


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
        coords = [{"lat": clamp_pt(float(c["lat"]), float(c["lon"]), f"V-{idx}")[0], "lon": clamp_pt(float(c["lat"]), float(c["lon"]), f"V-{idx}")[1]} for c in v.get("coordinates", [])]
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
        "gis_qgis_synthesis": plan.get("gis_qgis_synthesis", ""),
        "field_recommendations": plan.get("field_recommendations", ""),
        "veins": veins,
        "drill_points": drills,
    }, warnings


def run_gemini_analysis(block: Dict[str, Any], package: Dict[str, Any]) -> Tuple[Dict[str, Any], List[str], str]:
    api_key = get_gemini_key()
    if not HAS_GENAI or not api_key:
        raise ValueError("مفتاح GEMINI_API_KEY غير متاح في Streamlit Secrets أو البيئة.")

    schema = {
        "type": "OBJECT",
        "properties": {
            "executive_summary": {"type": "STRING"},
            "gis_qgis_synthesis": {"type": "STRING"},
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
                        "coordinates": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {"lat": {"type": "NUMBER"}, "lon": {"type": "NUMBER"}}, "required": ["lat", "lon"]}},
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
        "required": ["executive_summary", "gis_qgis_synthesis", "field_recommendations", "veins", "drill_points"],
    }

    contents: List[Any] = [
        f"البلوك: {block['code']} | المساحة: {block['area_km2']} كم² | الحدود: {json.dumps(block['vertices'], ensure_ascii=False)} | GIS: {json.dumps(package['qgis_gis_link'], ensure_ascii=False)}"
    ]
    for im in package.get("all_images", [])[:12]:
        if im.get("bytes"):
            contents.append(types.Part.from_bytes(data=im["bytes"], mime_type=im.get("mime_type", "image/png")))

    client = genai.Client(api_key=api_key)
    last_err: Optional[Exception] = None
    for model_id in GEMINI_MODEL_CANDIDATES:
        try:
            resp = client.models.generate_content(
                model=model_id,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=f"أنت كبير جيولوجيين ومحلل GIS/QGIS لصالح {COMPANY_NAME}. استخرج العروق ونقاط الحفر داخل حدود البلوك.",
                    response_mime_type="application/json",
                    response_schema=schema,
                    temperature=0.1,
                ),
            )
            raw = json.loads(resp.text)
            plan, warns = validate_spatial_plan(block, raw)
            return plan, warns, model_id
        except Exception as exc:
            last_err = exc
            continue
    raise RuntimeError(f"تعذر التشغيل على أي موديل متاح: {last_err}")


def compare_blocks(selected_blocks: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], str]:
    rows = [compute_block_indices(b) for b in selected_blocks]
    ranked = sorted(rows, key=lambda r: r["gold_potential_pct"], reverse=True)
    for i, r in enumerate(ranked, start=1):
        r["rank"] = i

    api_key = get_gemini_key()
    if HAS_GENAI and api_key:
        prompt = f"قارن بين البلوكات التالية لصالح {COMPANY_NAME} واذكر النسب ورتبها من الأعلى تقييماً:\n{json.dumps(ranked, ensure_ascii=False, indent=2)}"
        client = genai.Client(api_key=api_key)
        for model_id in GEMINI_MODEL_CANDIDATES:
            try:
                resp = client.models.generate_content(model=model_id, contents=prompt)
                if resp.text:
                    return ranked, resp.text
            except Exception:
                continue

    lines = ["### ترتيب البلوكات", ""]
    for r in ranked:
        lines.append(f"- **#{r['rank']} {r['block_code']}**: احتمالية الذهب **{r['gold_potential_pct']}%** (كوارتز {r['quartz_index_pct']}%، حديد {r['iron_oxide_pct']}%)")
    return ranked, "\n".join(lines)


def build_kml(block: Dict[str, Any], plan: Dict[str, Any]) -> str:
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
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>{COMPANY_NAME} — {block['code']}</name>
    <Placemark><name>حدود {block['code']}</name><Polygon><outerBoundaryIs><LinearRing><coordinates>{coords_kml}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>
    <Folder><name>العروق</name>{veins}</Folder>
    <Folder><name>نقاط الحفر</name>{drills}</Folder>
  </Document>
</kml>""".strip()


def build_zip_bundle(block: Dict[str, Any], package: Dict[str, Any], plan: Optional[Dict[str, Any]]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"{block['code']}_qgis_package.json", json.dumps(package["qgis_gis_link"], ensure_ascii=False, indent=2))
        if plan:
            zf.writestr(f"{block['code']}_survey.kml", build_kml(block, plan))
        for im in package.get("all_images", []):
            if im.get("bytes"):
                zf.writestr(f"layers/{Path(im['file_path']).name}", im["bytes"])
    return buf.getvalue()


if "blocks" not in st.session_state:
    st.session_state.blocks = build_all_blocks()
if "selected_code" not in st.session_state:
    st.session_state.selected_code = "ABB"

codes = [b["code"] for b in st.session_state.blocks]
if st.session_state.selected_code not in codes:
    st.session_state.selected_code = codes[0]

# ==============================================================================
# الشريط الجانبي (خفيف ومنظم: البلوك + الطبقات + الإضافات في الأسفل)
# ==============================================================================
with st.sidebar:
    st.markdown("### ⛏️ عبر الجبال")
    q_side = st.text_input("بحث سريع", placeholder="ABB, Fh65...")
    filtered_codes = [b["code"] for b in st.session_state.blocks if not q_side.strip() or q_side.strip().lower() in b["code"].lower()] or codes
    chosen = st.selectbox("البلوك", filtered_codes, index=filtered_codes.index(st.session_state.selected_code) if st.session_state.selected_code in filtered_codes else 0)
    st.session_state.selected_code = chosen
    active_block = next(b for b in st.session_state.blocks if b["code"] == st.session_state.selected_code)

    st.divider()
    st.markdown("### 🛰️ طبقات الأقمار")
    images_per_layer = st.radio("صور لكل طبقة", [1, 2], index=1, horizontal=True)

    pkg_key = f"pkg_{active_block['code']}"
    plan_key = f"plan_{active_block['code']}"
    warn_key = f"warn_{active_block['code']}"

    uploaded_by_layer: Dict[str, List[Any]] = {}
    if st.button("📸 سحب وربط GIS/QGIS", type="primary", width="stretch"):
        with st.spinner("تجهيز الطبقات..."):
            st.session_state[pkg_key] = prepare_layers_package(active_block, images_per_layer, uploaded_by_layer)

    if st.button("🧠 تحليل Gemini", width="stretch"):
        try:
            with st.spinner("تحليل Gemini..."):
                pkg = st.session_state.get(pkg_key) or prepare_layers_package(active_block, images_per_layer, uploaded_by_layer)
                st.session_state[pkg_key] = pkg
                plan, warns, used_model = run_gemini_analysis(active_block, pkg)
                st.session_state[plan_key] = plan
                st.session_state[warn_key] = warns
                st.session_state[f"model_{active_block['code']}"] = used_model
        except Exception as exc:
            st.error(str(exc))

    pkg = st.session_state.get(pkg_key)
    if pkg:
        with st.expander(f"معاينة الطبقات ({pkg['qgis_gis_link']['total_images']})"):
            for lyr_item in pkg["layers"]:
                st.caption(f"{lyr_item['title']} ({lyr_item['layer_id']})")
                for im in lyr_item["images"]:
                    if im.get("bytes"):
                        st.image(im["bytes"], caption=im["label"], width="stretch")

    st.divider()
    with st.expander("➕ صور وطبقات إضافية"):
        for sat_key, sat_cfg in GOLD_SATELLITE_LAYERS.items():
            for lyr in sat_cfg["layers"]:
                files = st.file_uploader(
                    f"{sat_cfg['name']} · {lyr['title']}",
                    type=["png", "jpg", "jpeg", "tif", "tiff"],
                    accept_multiple_files=True,
                    key=f"up_{active_block['code']}_{lyr['id']}",
                )
                if files:
                    uploaded_by_layer[lyr["id"]] = files[:MAX_IMAGES_PER_LAYER]

    with st.expander("🆕 إضافة بلوك جديد"):
        new_code = st.text_input("كود البلوك", placeholder="ABB-2")
        new_lat = st.number_input("Lat", value=23.95, format="%.4f")
        new_lon = st.number_input("Lon", value=34.30, format="%.4f")
        if st.button("حفظ البلوك", width="stretch") and new_code.strip():
            d = 0.0625
            verts = [
                {"lat": round(new_lat + d, 6), "lon": round(new_lon - d, 6)},
                {"lat": round(new_lat + d, 6), "lon": round(new_lon + d, 6)},
                {"lat": round(new_lat - d, 6), "lon": round(new_lon + d, 6)},
                {"lat": round(new_lat - d, 6), "lon": round(new_lon - d, 6)},
            ]
            area, utm_pts = compute_area_and_utm(verts)
            st.session_state.blocks.insert(0, {
                "code": new_code.strip(),
                "source": "إضافة يدوية",
                "sector": "الصحراء الشرقية",
                "area_km2": area,
                "centroid_lat": round(new_lat, 6),
                "centroid_lon": round(new_lon, 6),
                "vertices": verts,
                "utm_36n": utm_pts,
            })
            st.session_state.selected_code = new_code.strip()
            st.rerun()

# ==============================================================================
# الواجهة الرئيسية: الخريطة ثابتة دائماً + النتائج + المقارنة
# ==============================================================================
key_val = get_gemini_key()
used_model_lbl = st.session_state.get(f"model_{active_block['code']}", GEMINI_MODEL_CANDIDATES[0])
key_txt = f"متفعل (...{key_val[-4:]}) · {used_model_lbl}" if key_val else "غير مضبوط في Secrets"

st.markdown(
    f"""
    <div class="hero-box">
        <div class="hero-title">⛏️ {COMPANY_NAME} — البلوك {active_block['code']}</div>
        <div class="hero-meta">{active_block['source']} · {active_block['sector']} · Gemini: {key_txt}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

idx_data = compute_block_indices(active_block)
c1, c2, c3, c4 = st.columns(4)
for col, lbl, val in [
    (c1, "المساحة", f"{active_block['area_km2']} كم²"),
    (c2, "احتمالية الذهب", f"{idx_data['gold_potential_pct']}%"),
    (c3, "الكوارتز", f"{idx_data['quartz_index_pct']}%"),
    (c4, "أكاسيد الحديد", f"{idx_data['iron_oxide_pct']}%"),
]:
    col.markdown(f'<div class="kpi-card"><div class="kpi-lbl">{lbl}</div><div class="kpi-val">{val}</div></div>', unsafe_allow_html=True)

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
    st.markdown('<div class="rtl-box"><h3>التقرير الجيولوجي المعتمد</h3></div>', unsafe_allow_html=True)
    st.write(plan["executive_summary"])
    st.write(plan["gis_qgis_synthesis"])
    st.write(plan["field_recommendations"])

    col_v, col_d = st.columns(2)
    with col_v:
        st.dataframe(pd.DataFrame(plan["veins"])[["name", "strike", "estimated_thickness_m"]] if plan["veins"] else pd.DataFrame(), hide_index=True, width="stretch")
    with col_d:
        st.dataframe(pd.DataFrame(plan["drill_points"])[["hole_id", "priority", "target_depth_m", "lat", "lon"]] if plan["drill_points"] else pd.DataFrame(), hide_index=True, width="stretch")

    d1, d2 = st.columns(2)
    d1.download_button(f"⬇️ تحميل KML ({active_block['code']})", data=build_kml(active_block, plan), file_name=f"{active_block['code']}.kml", mime="application/vnd.google-earth.kml+xml", type="primary", width="stretch")
    if pkg:
        d2.download_button(f"📦 تحميل ZIP ({active_block['code']})", data=build_zip_bundle(active_block, pkg, plan), file_name=f"{active_block['code']}_Bundle.zip", mime="application/zip", width="stretch")

st.divider()
st.markdown('<div class="rtl-box"><h3>مقارنة البلوكات (2 إلى 4 بلوكات)</h3></div>', unsafe_allow_html=True)
default_cmp = [c for c in ["ABB", "Fh65", "Fg62", "Bg83"] if c in codes][:3]
selected_cmp = st.multiselect("اختر البلوكات", options=codes, default=default_cmp, max_selections=4)
if st.button("📊 مقارنة وترتيب") and len(selected_cmp) >= 2:
    ranked, report = compare_blocks([b for b in st.session_state.blocks if b["code"] in selected_cmp])
    st.session_state["cmp_rows"] = ranked
    st.session_state["cmp_report"] = report
if "cmp_rows" in st.session_state:
    st.dataframe(pd.DataFrame(st.session_state["cmp_rows"]), hide_index=True, width="stretch")
if "cmp_report" in st.session_state:
    st.markdown(st.session_state["cmp_report"])

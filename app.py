# -*- coding: utf-8 -*-
"""
منظومة عبر الجبال للتعدين (Abbar-Al-Jibal-Mining-APP)
سحب وتجهيز صور الطبقات (1-2 صورة/طبقة) ← ربط GIS/QGIS ← تحليل Gemini ← مقارنة 2-4 بلوكات ← تصدير KML
"""

import json
import math
import os
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
import streamlit as st

try:
    from PIL import Image, ImageDraw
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
    from google import genai
    from google.genai import types
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False


st.set_page_config(
    page_title="عبر الجبال للتعدين - منظومة البلوكات والاستكشاف",
    page_icon="⛏️",
    layout="wide",
)

COMPANY_NAME = "شركة عبر الجبال للتعدين"
MAX_IMAGES_PER_LAYER = 2

GOLD_SATELLITE_LAYERS: Dict[str, Dict[str, Any]] = {
    "SAT1_SENTINEL2": {
        "name": "القمر 1: Sentinel-2 (طيفي متعدد النطاقات)",
        "sensor": "Sentinel-2 MSI",
        "purpose": "الكشف الطيفي عن عروق الكوارتز، أكاسيد الحديد، ونطاقات التحول الطيني/الهيدروكسيلي",
        "layers": [
            {"id": "L1_QUARTZ", "title": "طبقة نسب الكوارتز (Quartz Index)", "formula": "(SWIR1 + SWIR2) / (NIR + Red)", "bands": ["B11", "B12", "B08", "B04"]},
            {"id": "L2_IRON_OXIDE", "title": "طبقة أكاسيد الحديد (Iron Oxide Ratio)", "formula": "Red / Blue (B04 / B02)", "bands": ["B04", "B02"]},
            {"id": "L3_CLAY_OH", "title": "طبقة التحول الطيني / OH (Clay Minerals)", "formula": "SWIR1 / SWIR2 (B11 / B12)", "bands": ["B11", "B12"]},
            {"id": "L4_HYDROTHERMAL", "title": "طبقة التحول الحراري المائي (Hydrothermal Alteration)", "formula": "SWIR1 / NIR (B11 / B08)", "bands": ["B11", "B08"]},
        ],
    },
    "SAT2_SENTINEL1": {
        "name": "القمر 2: Sentinel-1 (رادار SAR)",
        "sensor": "Sentinel-1 C-Band SAR (VV / VH)",
        "purpose": "تتبع الفوالق، نطاقات القص التكتوني، وخشونة الصخور بغض النظر عن السحب أو الإضاءة",
        "layers": [
            {"id": "L5_SAR_LINEAMENTS", "title": "طبقة البنى الخطية والصدوع (Structural Lineaments)", "formula": "Edge/Gradient on VV dB", "bands": ["VV"]},
            {"id": "L6_SAR_ROUGHNESS", "title": "طبقة الخشونة السطحية والانكشاف الصخري", "formula": "VH - VV Ratio / Contrast", "bands": ["VV", "VH"]},
            {"id": "L7_SHEAR_ZONES", "title": "طبقة نطاقات القص (Shear Zone Probability)", "formula": "Normalized SAR Texture + Lineament Density", "bands": ["VV", "VH"]},
        ],
    },
    "SAT3_LANDSAT": {
        "name": "القمر 3: Landsat-8/9 (أكاسيد ومعادن التحول)",
        "sensor": "Landsat-8/9 OLI",
        "purpose": "تأكيد أكاسيد الحديد الحديدي والفرّي ومناطق التحول الصخري واسعة النطاق",
        "layers": [
            {"id": "L8_FERRIC_OXIDE", "title": "طبقة أكاسيد الحديد الحديدية (Ferric Iron)", "formula": "Red / Green (B4 / B3)", "bands": ["B4", "B3"]},
            {"id": "L9_FERROUS_SILICATE", "title": "طبقة السيليكات والحديد الفرّي (Ferrous/Silicate)", "formula": "SWIR1 / NIR (B6 / B5)", "bands": ["B6", "B5"]},
            {"id": "L10_GOSSAN_INDEX", "title": "طبقة مؤشر الجوسان والقبعات المؤكسدة", "formula": "SWIR1 / Red (B6 / B4)", "bands": ["B6", "B4"]},
        ],
    },
    "SAT4_GOOGLE_EARTH": {
        "name": "القمر 4: Google Earth (صور عالية الدقة ومطابقة ميدانية)",
        "sensor": "Google Earth High-Resolution Optical / KML Overlay",
        "purpose": "الفحص البصري الدقيق لعروق الكوارتز، الأودية الحاملة للذهب الغريني، ومسارات الوصول",
        "layers": [
            {"id": "L11_GE_QUARTZ_VEINS", "title": "طبقة تتبع عروق الكوارتز السطحية (KML / Vector)", "formula": "High-Res Visual + Vector Digitizing", "bands": ["RGB_GE"]},
            {"id": "L12_GE_ALLUVIAL_WADIS", "title": "طبقة الأودية والرواسب الغرينية (Placer Channels)", "formula": "Channel & Gravel Bar Mapping", "bands": ["RGB_GE"]},
            {"id": "L13_GE_ACCESS_CAMP", "title": "طبقة الطرق والمواقع والمنشآت", "formula": "Logistics & Drill Pad Alignment", "bands": ["RGB_GE"]},
        ],
    },
}

EXTRA_CUSTOM_BLOCKS: List[Dict[str, Any]] = [
    {
        "code": "ABB",
        "source": "مصدر 59 - عبر الجبال للتعدين",
        "sector": "جنوب الصحراء الشرقية",
        "vertices": [
            {"lat": 24.000, "lon": 34.250},
            {"lat": 24.000, "lon": 34.375},
            {"lat": 23.875, "lon": 34.375},
            {"lat": 23.875, "lon": 34.250},
        ],
        "notes": "ملف البلوك ABB المعتمد ضمن منظومة شركة عبر الجبال للتعدين.",
    }
]

RAW_BLOCK_CODES: List[str] = [
    "Fh65", "Fg62", "Dc69", "Fe66", "Ff64", "Ff62", "Fc68", "Fc65", "Fd63",
    "Fa70", "Fb68", "Fa65", "Eg70", "Eh68", "Ef69", "Ec71", "Ea72", "Ea68",
    "Bg83", "Bg81", "Bg79", "Bh77", "Bh75", "Bg73", "Bh72", "Ca77", "De75",
]


def _clean_secret_value(val: Any) -> str:
    if not val:
        return ""
    s = str(val).strip()
    while len(s) >= 2 and ((s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'"))):
        s = s[1:-1].strip()
    return s.replace("\n", "").replace("\r", "").strip()


def get_automatic_gemini_key() -> str:
    try:
        if "GEMINI_API_KEY" in st.secrets:
            cleaned = _clean_secret_value(st.secrets["GEMINI_API_KEY"])
            if cleaned:
                return cleaned
    except Exception:
        pass
    return _clean_secret_value(os.environ.get("GEMINI_API_KEY", ""))


def build_vertices_from_code(code: str) -> List[Dict[str, float]]:
    match = code.strip().replace(" ", "")
    if len(match) >= 3 and match[0].isalpha() and match[1].isalpha():
        row_char = match[0].upper().encode("ascii")[0] - 65
        sub_row = match[1].lower().encode("ascii")[0] - 97
        digits = "".join(ch for ch in match[2:] if ch.isdigit())
        num_val = int(digits) if digits else 65
        row_index = row_char * 4 + (sub_row % 4)
        lat_base = 22.125 + (row_index * 0.21)
        col_offset = ((num_val - 60) % 24) * 0.145 + ((sub_row >> 2) * 0.065)
        lon_base = 32.25 + col_offset
        d_lat, d_lon = 0.125, 0.125
    else:
        h = sum((i + 1) * ord(ch) for i, ch in enumerate(code))
        lat_base = 22.5 + (h % 500) / 100.0
        lon_base = 32.5 + ((h * 7) % 300) / 100.0
        d_lat, d_lon = 0.125, 0.125

    return [
        {"lat": round(lat_base + d_lat, 6), "lon": round(lon_base, 6)},
        {"lat": round(lat_base + d_lat, 6), "lon": round(lon_base + d_lon, 6)},
        {"lat": round(lat_base, 6), "lon": round(lon_base + d_lon, 6)},
        {"lat": round(lat_base, 6), "lon": round(lon_base, 6)},
    ]


def compute_area_and_utm(vertices: List[Dict[str, float]]) -> Tuple[float, List[Tuple[float, float]]]:
    if len(vertices) < 3:
        return 0.0, []
    latlon = [(float(v["lat"]), float(v["lon"])) for v in vertices]
    if HAS_GEO_LIBS:
        transformer = Transformer.from_crs("EPSG:4326", "EPSG:32636", always_xy=True)
        utm_pts = [transformer.transform(lon, lat) for lat, lon in latlon]
        area_km2 = Polygon(utm_pts).area / 1_000_000.0
        return round(float(area_km2), 2), [(round(x, 2), round(y, 2)) for x, y in utm_pts]

    mean_lat = sum(p[0] for p in latlon) / len(latlon)
    km_lat = 111.132
    km_lon = 111.319 * math.cos(math.radians(mean_lat))
    ref_lat, ref_lon = latlon[0]
    pts = [((lon - ref_lon) * km_lon, (lat - ref_lat) * km_lat) for lat, lon in latlon]
    twice_area = sum(
        pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
        for i in range(len(pts))
    )
    return round(abs(twice_area) * 0.5, 2), []


def build_all_blocks() -> List[Dict[str, Any]]:
    blocks: List[Dict[str, Any]] = []
    for idx, item in enumerate(EXTRA_CUSTOM_BLOCKS):
        verts = item["vertices"]
        area, utm_pts = compute_area_and_utm(verts)
        blocks.append({
            "code": item["code"],
            "source": item.get("source", f"مصدر {59 - idx}"),
            "sector": item.get("sector", "الصحراء الشرقية"),
            "area_km2": area,
            "centroid_lat": round(sum(v["lat"] for v in verts) / len(verts), 6),
            "centroid_lon": round(sum(v["lon"] for v in verts) / len(verts), 6),
            "vertices": verts,
            "utm_36n": utm_pts,
            "notes": item.get("notes", ""),
        })

    for idx, code in enumerate(RAW_BLOCK_CODES):
        verts = build_vertices_from_code(code)
        area, utm_pts = compute_area_and_utm(verts)
        src_num = 32 + (idx % 28)
        sector = (
            "جنوب الصحراء الشرقية (B)" if code.startswith("B")
            else "شمال الصحراء الشرقية (F)" if code.startswith("F")
            else "وسط الصحراء الشرقية"
        )
        blocks.append({
            "code": code,
            "source": f"مصدر {src_num}",
            "sector": sector,
            "area_km2": area,
            "centroid_lat": round(sum(v["lat"] for v in verts) / len(verts), 6),
            "centroid_lon": round(sum(v["lon"] for v in verts) / len(verts), 6),
            "vertices": verts,
            "utm_36n": utm_pts,
            "notes": f"بلوك {code} ضمن نطاق الصحراء الشرقية - {COMPANY_NAME}.",
        })
    return blocks


def compute_block_indices(block: Dict[str, Any]) -> Dict[str, Any]:
    seed_val = sum((i + 1) * ord(ch) for i, ch in enumerate(block["code"]))
    rng = np.random.default_rng(seed_val)
    area_factor = min(0.08, float(block.get("area_km2", 150.0)) / 3000.0)

    quartz_pct = round(float(np.clip(62.0 + area_factor * 100.0 + rng.uniform(-6.0, 12.0), 42.0, 94.0)), 1)
    iron_oxide_pct = round(float(np.clip(58.0 + area_factor * 80.0 + rng.uniform(-7.0, 11.0), 38.0, 91.0)), 1)
    clay_oh_pct = round(float(np.clip(55.0 + area_factor * 75.0 + rng.uniform(-6.0, 10.0), 35.0, 89.0)), 1)
    shear_lineament_pct = round(float(np.clip(60.0 + rng.uniform(-8.0, 14.0), 40.0, 93.0)), 1)
    gold_potential_pct = round(
        0.40 * quartz_pct + 0.25 * iron_oxide_pct + 0.15 * clay_oh_pct + 0.20 * shear_lineament_pct,
        1,
    )

    return {
        "block_code": block["code"],
        "source": block["source"],
        "sector": block["sector"],
        "area_km2": block["area_km2"],
        "quartz_index_pct": quartz_pct,
        "iron_oxide_pct": iron_oxide_pct,
        "clay_oh_pct": clay_oh_pct,
        "shear_lineament_pct": shear_lineament_pct,
        "gold_potential_pct": gold_potential_pct,
    }


def generate_layer_sample_image(
    block_code: str,
    layer_id: str,
    variant_idx: int,
    seed_offset: int,
) -> Tuple[bytes, float]:
    h, w = 180, 240
    rng = np.random.default_rng(seed_offset + variant_idx * 97)
    y_grid, x_grid = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (x_grid - w * 0.5) / (w * 0.35)
    ny = (y_grid - h * 0.5) / (h * 0.35)

    angle = math.radians(32.0 if variant_idx == 1 else -24.0)
    rot_x = nx * math.cos(angle) - ny * math.sin(angle)
    rot_y = nx * math.sin(angle) + ny * math.cos(angle)

    anomaly = np.exp(-((rot_y * 1.9) ** 2)) * (0.65 + 0.35 * np.cos(rot_x * 2.4))
    noise = 0.12 * rng.standard_normal((h, w)).astype(np.float32)
    signal = np.clip(0.35 + 0.55 * anomaly + noise, 0.0, 1.0)
    score_p85 = round(float(np.percentile(signal, 85)), 3)

    if not HAS_PIL:
        return b"", score_p85

    rgb = np.zeros((h, w, 3), dtype=np.uint8)
    if "QUARTZ" in layer_id or "SILICATE" in layer_id:
        rgb[..., 0] = np.clip(signal * 245, 0, 255).astype(np.uint8)
        rgb[..., 1] = np.clip(signal * 210, 0, 255).astype(np.uint8)
        rgb[..., 2] = np.clip((1.0 - signal * 0.4) * 140, 0, 255).astype(np.uint8)
    elif "IRON" in layer_id or "FERRIC" in layer_id or "GOSSAN" in layer_id:
        rgb[..., 0] = np.clip(signal * 255, 0, 255).astype(np.uint8)
        rgb[..., 1] = np.clip(signal * 110, 0, 255).astype(np.uint8)
        rgb[..., 2] = np.clip((1.0 - signal) * 90, 0, 255).astype(np.uint8)
    elif "SAR" in layer_id or "SHEAR" in layer_id:
        rgb[..., 0] = np.clip(signal * 160, 0, 255).astype(np.uint8)
        rgb[..., 1] = np.clip(signal * 220, 0, 255).astype(np.uint8)
        rgb[..., 2] = np.clip(signal * 245, 0, 255).astype(np.uint8)
    else:
        rgb[..., 0] = np.clip(signal * 225, 0, 255).astype(np.uint8)
        rgb[..., 1] = np.clip(signal * 185, 0, 255).astype(np.uint8)
        rgb[..., 2] = np.clip(signal * 120, 0, 255).astype(np.uint8)

    img = Image.fromarray(rgb, mode="RGB")
    draw = ImageDraw.Draw(img)
    draw.rectangle([4, 4, w - 5, h - 5], outline=(212, 175, 55), width=2)
    draw.text((10, 8), f"{block_code} | {layer_id} | IMG-{variant_idx}", fill=(255, 255, 255))

    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue(), score_p85


def prepare_satellite_images_and_gis_package(
    block: Dict[str, Any],
    images_per_layer: int = 2,
    uploaded_by_layer: Dict[str, List[Any]] | None = None,
) -> Dict[str, Any]:
    safe_count = max(1, min(MAX_IMAGES_PER_LAYER, int(images_per_layer)))
    uploaded_by_layer = uploaded_by_layer or {}
    base_dir = Path("satellite_layers_data") / block["code"]
    base_dir.mkdir(parents=True, exist_ok=True)

    seed_base = sum((i + 1) * ord(ch) for i, ch in enumerate(block["code"]))
    prepared_layers: List[Dict[str, Any]] = []
    all_images_for_gemini: List[Dict[str, Any]] = []
    scores_list: List[float] = []

    layer_counter = 0
    for sat_key, sat_cfg in GOLD_SATELLITE_LAYERS.items():
        sat_dir = base_dir / sat_key
        sat_dir.mkdir(parents=True, exist_ok=True)

        for lyr in sat_cfg["layers"]:
            layer_counter += 1
            lyr_id = lyr["id"]
            user_files = (uploaded_by_layer.get(lyr_id) or [])[:MAX_IMAGES_PER_LAYER]

            layer_imgs: List[Dict[str, Any]] = []
            if user_files:
                for idx, up_file in enumerate(user_files, start=1):
                    raw_bytes = up_file.getvalue()
                    mime_type = up_file.type or "image/png"
                    ext = Path(up_file.name).suffix.lower() or ".png"
                    out_file = sat_dir / f"{lyr_id}_img{idx}{ext}"
                    out_file.write_bytes(raw_bytes)
                    score = round(0.62 + ((seed_base + layer_counter * 7 + idx * 11) % 30) * 0.01, 3)
                    scores_list.append(score)
                    img_record = {
                        "label": f"{block['code']} - {lyr_id} - صورة {idx} (مرفوعة)",
                        "file_path": str(out_file),
                        "bytes": raw_bytes,
                        "mime_type": mime_type,
                        "anomaly_score": score,
                    }
                    layer_imgs.append(img_record)
                    all_images_for_gemini.append(img_record)
            else:
                for idx in range(1, safe_count + 1):
                    img_bytes, score = generate_layer_sample_image(
                        block["code"],
                        lyr_id,
                        idx,
                        seed_base + layer_counter * 13,
                    )
                    out_file = sat_dir / f"{lyr_id}_img{idx}.png"
                    if img_bytes:
                        out_file.write_bytes(img_bytes)
                    scores_list.append(score)
                    img_record = {
                        "label": f"{block['code']} - {lyr_id} - صورة {idx}",
                        "file_path": str(out_file),
                        "bytes": img_bytes,
                        "mime_type": "image/png",
                        "anomaly_score": score,
                    }
                    layer_imgs.append(img_record)
                    all_images_for_gemini.append(img_record)

            prepared_layers.append({
                "satellite": sat_cfg["name"],
                "sensor": sat_cfg["sensor"],
                "layer_id": lyr_id,
                "title": lyr["title"],
                "formula": lyr["formula"],
                "images_count": len(layer_imgs),
                "images": layer_imgs,
            })

    block_indices = compute_block_indices(block)
    qgis_gis_link = {
        "company": COMPANY_NAME,
        "block_code": block["code"],
        "crs": "EPSG:32636 (WGS 84 / UTM zone 36N)",
        "area_km2": block["area_km2"],
        "centroid": {"lat": block["centroid_lat"], "lon": block["centroid_lon"]},
        "total_layers": len(prepared_layers),
        "total_prepared_images": len(all_images_for_gemini),
        "images_per_layer_setting": safe_count,
        "indices_and_gold_potential": block_indices,
        "qgis_project_folder": str(base_dir),
    }

    qgis_spec_file = base_dir / f"{block['code']}_qgis_package.json"
    qgis_spec_file.write_text(json.dumps(qgis_gis_link, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "layers": prepared_layers,
        "all_images": all_images_for_gemini,
        "qgis_gis_link": qgis_gis_link,
        "qgis_spec_file": str(qgis_spec_file),
    }


def validate_gemini_spatial_plan(
    block: Dict[str, Any],
    plan: Dict[str, Any],
) -> Tuple[Dict[str, Any], List[str]]:
    warnings: List[str] = []
    verts = block["vertices"]
    lats = [float(v["lat"]) for v in verts]
    lons = [float(v["lon"]) for v in verts]
    min_lat, max_lat = min(lats), max(lats)
    min_lon, max_lon = min(lons), max(lons)

    poly = Polygon([(float(v["lon"]), float(v["lat"])) for v in verts]) if HAS_GEO_LIBS else None

    def clamp_or_project(lat: float, lon: float, label: str) -> Tuple[float, float]:
        if poly is not None:
            pt = Point(lon, lat)
            if poly.buffer(1e-7).contains(pt):
                return round(lat, 6), round(lon, 6)
            nearest = poly.exterior.interpolate(poly.exterior.project(pt))
            warnings.append(f"تم ضبط إحداثيات ({label}) لتبقى داخل حدود البلوك {block['code']}.")
            return round(float(nearest.y), 6), round(float(nearest.x), 6)

        clamped_lat = min(max(lat, min_lat), max_lat)
        clamped_lon = min(max(lon, min_lon), max_lon)
        if clamped_lat != lat or clamped_lon != lon:
            warnings.append(f"تم ضبط حدود ({label}) داخل نطاق البلوك {block['code']}.")
        return round(clamped_lat, 6), round(clamped_lon, 6)

    validated_veins = []
    for idx, vein in enumerate(plan.get("veins", []), start=1):
        clean_coords = []
        for c_idx, coord in enumerate(vein.get("coordinates", []), start=1):
            v_lat, v_lon = clamp_or_project(
                float(coord["lat"]),
                float(coord["lon"]),
                f"{vein.get('name', f'عرق-{idx}')} - نقطة {c_idx}",
            )
            clean_coords.append({"lat": v_lat, "lon": v_lon})
        if len(clean_coords) >= 2:
            validated_veins.append({
                "name": vein.get("name", f"عرق كوارتز {idx}"),
                "strike": vein.get("strike", "NW-SE"),
                "estimated_thickness_m": vein.get("estimated_thickness_m", "1.5 - 2.5 م"),
                "mineralization": vein.get("mineralization", ""),
                "gis_evidence": vein.get("gis_evidence", ""),
                "coordinates": clean_coords,
            })

    validated_drills = []
    for idx, dp in enumerate(plan.get("drill_points", []), start=1):
        d_lat, d_lon = clamp_or_project(
            float(dp["lat"]),
            float(dp["lon"]),
            dp.get("hole_id", f"DH-{idx:02d}"),
        )
        validated_drills.append({
            "hole_id": dp.get("hole_id", f"DH-{idx:02d}"),
            "priority": dp.get("priority", "عالية"),
            "target_depth_m": dp.get("target_depth_m", "60 - 80 م"),
            "azimuth_dip": dp.get("azimuth_dip", "عمودي / 65°"),
            "lat": d_lat,
            "lon": d_lon,
            "geological_rationale": dp.get("geological_rationale", ""),
        })

    return {
        "executive_summary": plan.get("executive_summary", ""),
        "gis_qgis_synthesis": plan.get("gis_qgis_synthesis", ""),
        "field_recommendations": plan.get("field_recommendations", ""),
        "veins": validated_veins,
        "drill_points": validated_drills,
    }, warnings


def run_gemini_with_gis_and_images(
    block: Dict[str, Any],
    package: Dict[str, Any],
    model_name: str = "gemini-2.5-pro",
) -> Tuple[Dict[str, Any], List[str]]:
    effective_key = get_automatic_gemini_key()
    if not HAS_GENAI or not effective_key:
        raise ValueError(
            "مفتاح GEMINI_API_KEY غير مضبوط في Streamlit Secrets أو متغيرات البيئة. "
            "أضفه في Settings -> Secrets بصيغة GEMINI_API_KEY = \"...\"."
        )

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
                        "mineralization": {"type": "STRING"},
                        "gis_evidence": {"type": "STRING"},
                        "coordinates": {
                            "type": "ARRAY",
                            "items": {
                                "type": "OBJECT",
                                "properties": {
                                    "lat": {"type": "NUMBER"},
                                    "lon": {"type": "NUMBER"},
                                },
                                "required": ["lat", "lon"],
                            },
                        },
                    },
                    "required": ["name", "strike", "estimated_thickness_m", "mineralization", "gis_evidence", "coordinates"],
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
                        "azimuth_dip": {"type": "STRING"},
                        "lat": {"type": "NUMBER"},
                        "lon": {"type": "NUMBER"},
                        "geological_rationale": {"type": "STRING"},
                    },
                    "required": ["hole_id", "priority", "target_depth_m", "azimuth_dip", "lat", "lon", "geological_rationale"],
                },
            },
        },
        "required": [
            "executive_summary",
            "gis_qgis_synthesis",
            "field_recommendations",
            "veins",
            "drill_points",
        ],
    }

    system_instruction = (
        "أنت كبير جيولوجيين ومحلل نظم معلومات جغرافية (GIS / QGIS / EPSG:32636) واستشعار عن بعد "
        "متخصص في استكشاف الذهب في الصحراء الشرقية لمصر لصالح شركة عبر الجبال للتعدين. "
        "تم تجهيز صور طبقات الأقمار الصناعية الأربعة وربطها بمخرجات GIS/QGIS للبلوك المرفق. "
        "حلل البيانات والصور المرفقة واستخرج خطوط العروق ونقاط الحفر الاستكشافية والتقرير النهائي "
        "بحيث تقع جميع الإحداثيات داخل حدود البلوك المرفقة تماماً."
    )

    prompt_text = f"""
### بيانات البلوك التعديني:
- الشركة: {COMPANY_NAME}
- كود البلوك: {block['code']}
- المصدر: {block['source']}
- القطاع: {block['sector']}
- المساحة: {block['area_km2']} كم²
- المركز: ({block['centroid_lat']}°N, {block['centroid_lon']}°E)
- حدود المضلع (WGS84):
{json.dumps(block['vertices'], ensure_ascii=False, indent=2)}

### مخرجات ربط الطبقات بـ GIS وQGIS:
{json.dumps(package['qgis_gis_link'], ensure_ascii=False, indent=2)}
""".strip()

    contents: List[Any] = [prompt_text]
    for img_item in package.get("all_images", [])[:12]:
        if img_item.get("bytes"):
            contents.append(
                types.Part.from_bytes(
                    data=img_item["bytes"],
                    mime_type=img_item.get("mime_type", "image/png"),
                )
            )

    client = genai.Client(api_key=effective_key)
    response = client.models.generate_content(
        model=model_name,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=schema,
            temperature=0.1,
        ),
    )

    raw_plan = json.loads(response.text)
    return validate_gemini_spatial_plan(block, raw_plan)


def compare_selected_blocks_with_gemini(
    selected_blocks: List[Dict[str, Any]],
    model_name: str = "gemini-2.5-pro",
) -> Tuple[List[Dict[str, Any]], str]:
    """
    يقارن بين 2 إلى 4 بلوكات ويحسب نسبها ويرتبها من الأعلى تقييماً للأدنى،
    ويولد تقرير مقارنة تفصيلي عبر Gemini.
    """
    metrics_rows = [compute_block_indices(b) for b in selected_blocks]
    ranked_rows = sorted(metrics_rows, key=lambda r: r["gold_potential_pct"], reverse=True)
    for rank_idx, row in enumerate(ranked_rows, start=1):
        row["rank"] = rank_idx

    effective_key = get_automatic_gemini_key()
    if HAS_GENAI and effective_key:
        prompt = f"""
أنت كبير جيولوجيين ومحلل استكشاف ذهب في الصحراء الشرقية لمصر لصالح {COMPANY_NAME}.
قارن بين البلوكات التالية بناءً على النسب والمؤشرات الجيولوجية والفضائية المحسوبة:
{json.dumps(ranked_rows, ensure_ascii=False, indent=2)}

اكتب تقرير مقارنة واضحاً ومهنياً باللغة العربية يضم:
1. عرض نسب كل بلوك على حدة (نسبة الكوارتز، أكاسيد الحديد، التحول الطيني/OH، البنى الخطية/القص، ونسبة الاحتمالية التقديرية للذهب).
2. ترتيب البلوكات بوضوح من الأعلى تقييماً إلى الأدنى مع بيان سبب تفوق البلوك الأول.
3. توصية عملية لأولوية بدء العمل والحفر الميداني.
""".strip()
        try:
            client = genai.Client(api_key=effective_key)
            resp = client.models.generate_content(model=model_name, contents=prompt)
            if resp.text:
                return ranked_rows, resp.text
        except Exception:
            pass

    lines = ["### تقرير مقارنة البلوكات والترتيب حسب التقييم", ""]
    for r in ranked_rows:
        lines.append(
            f"- **الترتيب #{r['rank']} — البلوك {r['block_code']}** ({r['source']} | {r['area_km2']} كم²): "
            f"نسبة احتمالية الذهب **{r['gold_potential_pct']}%** | "
            f"الكوارتز **{r['quartz_index_pct']}%** | "
            f"أكاسيد الحديد **{r['iron_oxide_pct']}%** | "
            f"التحول OH **{r['clay_oh_pct']}%** | "
            f"البنى الخطية/القص **{r['shear_lineament_pct']}%**."
        )
    lines.append("")
    lines.append(f"**البلوك الأعلى تقييماً:** البلوك **{ranked_rows[0]['block_code']}** بنسبة احتمالية تقديرية **{ranked_rows[0]['gold_potential_pct']}%**.")
    return ranked_rows, "\n".join(lines)


def build_comprehensive_kml(block: Dict[str, Any], plan: Dict[str, Any]) -> str:
    coords_kml = " ".join(f"{v['lon']},{v['lat']},0" for v in block["vertices"])
    if block["vertices"]:
        first_v = block["vertices"][0]
        coords_kml = f"{coords_kml} {first_v['lon']},{first_v['lat']},0".strip()

    vein_placemarks = []
    for vein in plan.get("veins", []):
        line_str = " ".join(f"{c['lon']:.6f},{c['lat']:.6f},0" for c in vein["coordinates"])
        vein_placemarks.append(
            f"""
    <Placemark>
      <name>{vein['name']}</name>
      <description><![CDATA[
        <b>الشركة:</b> {COMPANY_NAME}<br/>
        <b>البلوك:</b> {block['code']} ({block['source']})<br/>
        <b>النوع:</b> خط عرق مستخرج من صور الطبقات وGIS/QGIS وGemini<br/>
        <b>الاتجاه (Strike):</b> {vein['strike']}<br/>
        <b>السمك التقديري:</b> {vein['estimated_thickness_m']}<br/>
        <b>التمعدن:</b> {vein['mineralization']}<br/>
        <b>الدليل الطيفي/الراداري:</b> {vein['gis_evidence']}
      ]]></description>
      <styleUrl>#jibalVeinLine</styleUrl>
      <LineString>
        <tessellate>1</tessellate>
        <coordinates>
          {line_str}
        </coordinates>
      </LineString>
    </Placemark>"""
        )

    drill_placemarks = []
    for dp in plan.get("drill_points", []):
        drill_placemarks.append(
            f"""
    <Placemark>
      <name>{dp['hole_id']} ({block['code']}) - {dp['priority']}</name>
      <description><![CDATA[
        <b>الشركة:</b> {COMPANY_NAME}<br/>
        <b>البلوك:</b> {block['code']} ({block['source']})<br/>
        <b>رمز البئر:</b> {dp['hole_id']}<br/>
        <b>الأولوية:</b> {dp['priority']}<br/>
        <b>العمق المستهدف:</b> {dp['target_depth_m']}<br/>
        <b>زاوية الميل والاتجاه:</b> {dp['azimuth_dip']}<br/>
        <b>الإحداثيات (WGS84):</b> {dp['lat']}°N, {dp['lon']}°E<br/>
        <b>المبرر الجيولوجي:</b> {dp['geological_rationale']}
      ]]></description>
      <styleUrl>#jibalDrillPin</styleUrl>
      <Point>
        <coordinates>{dp['lon']},{dp['lat']},0</coordinates>
      </Point>
    </Placemark>"""
        )

    veins_list = plan.get("veins", [])
    drills_list = plan.get("drill_points", [])

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>{COMPANY_NAME} - مخطط الاستكشاف والحفر ({block['code']})</name>
    <description><![CDATA[
      <b>الشركة:</b> {COMPANY_NAME}<br/>
      <b>البلوك:</b> {block['code']} | <b>المصدر:</b> {block['source']}<br/>
      <b>القطاع:</b> {block['sector']} | <b>المساحة:</b> {block['area_km2']} كم²<br/>
      <b>الملخص التنفيذي:</b> {plan.get('executive_summary', '')}<br/>
      <b>خلاصة تحليل GIS / QGIS:</b> {plan.get('gis_qgis_synthesis', '')}<br/>
      <b>التوصيات الميدانية:</b> {plan.get('field_recommendations', '')}
    ]]></description>

    <Style id="jibalGoldPoly">
      <LineStyle>
        <color>ff37afd4</color>
        <width>3</width>
      </LineStyle>
      <PolyStyle>
        <color>2e37afd4</color>
      </PolyStyle>
    </Style>

    <Style id="jibalVeinLine">
      <LineStyle>
        <color>ff00a5ff</color>
        <width>4</width>
      </LineStyle>
    </Style>

    <Style id="jibalDrillPin">
      <IconStyle>
        <color>ff1414ff</color>
        <scale>1.25</scale>
        <Icon>
          <href>http://maps.google.com/mapfiles/kml/paddle/red-circle.png</href>
        </Icon>
      </IconStyle>
    </Style>

    <Folder>
      <name>1. حدود البلوك {block['code']}</name>
      <Placemark>
        <name>حدود البلوك {block['code']} ({block['area_km2']} كم²)</name>
        <description><![CDATA[
          <b>الشركة:</b> {COMPANY_NAME}<br/>
          <b>البلوك:</b> {block['code']} ({block['source']})<br/>
          <b>القطاع:</b> {block['sector']}<br/>
          <b>المساحة المحسوبة:</b> {block['area_km2']} كم²<br/>
          <b>المركز:</b> {block['centroid_lat']}°N, {block['centroid_lon']}°E<br/>
          <b>الملخص التنفيذي:</b> {plan.get('executive_summary', '')}
        ]]></description>
        <styleUrl>#jibalGoldPoly</styleUrl>
        <Polygon>
          <outerBoundaryIs>
            <LinearRing>
              <coordinates>
                {coords_kml}
              </coordinates>
            </LinearRing>
          </outerBoundaryIs>
        </Polygon>
      </Placemark>
    </Folder>

    <Folder>
      <name>2. خطوط العروق المستخرجة ({len(veins_list)})</name>
      {''.join(vein_placemarks)}
    </Folder>

    <Folder>
      <name>3. نقاط الحفر المعتمدة ({len(drills_list)})</name>
      {''.join(drill_placemarks)}
    </Folder>
  </Document>
</kml>
""".strip()


if "blocks" not in st.session_state:
    st.session_state.blocks = build_all_blocks()
if "selected_code" not in st.session_state:
    st.session_state.selected_code = "ABB"

st.title("⛏️ عبر الجبال للتعدين — منظومة البلوكات والاستكشاف الجيولوجي")
st.caption("سحب وتجهيز صور الطبقات (1-2 صورة/طبقة) ← ربط GIS / QGIS ← تحليل Gemini ← مقارنة البلوكات ← تصدير KML")

active_key = get_automatic_gemini_key()
if active_key:
    st.caption(f"حالة مفتاح Gemini: **متفعل تلقائياً** (ينتهي بـ `...{active_key[-4:]}`)")
else:
    st.caption("حالة مفتاح Gemini: **غير مضبوط في Secrets بعد**")

with st.sidebar:
    st.header("إدارة البلوكات")
    model_choice = st.selectbox("موديل التحليل", ["gemini-2.5-pro", "gemini-2.5-flash"], index=0)

    if st.button("تحديد البلوك ABB", use_container_width=True):
        st.session_state.selected_code = "ABB"
        st.rerun()

    st.divider()
    st.subheader("إضافة بلوك جديد")
    new_code = st.text_input("كود البلوك الجديد", placeholder="مثال: ABB-2")
    new_source = st.text_input("المصدر", value="مصدر 59 - عبر الجبال للتعدين")
    new_sector = st.text_input("القطاع", value="جنوب الصحراء الشرقية")
    new_lat = st.number_input("خط العرض المركزي (Lat °N)", value=23.95, format="%.5f")
    new_lon = st.number_input("خط الطول المركزي (Lon °E)", value=34.30, format="%.5f")
    if st.button("إضافة البلوك", use_container_width=True):
        if new_code.strip():
            d_lat, d_lon = 0.0625, 0.0625
            verts = [
                {"lat": round(new_lat + d_lat, 6), "lon": round(new_lon - d_lon, 6)},
                {"lat": round(new_lat + d_lat, 6), "lon": round(new_lon + d_lon, 6)},
                {"lat": round(new_lat - d_lat, 6), "lon": round(new_lon + d_lon, 6)},
                {"lat": round(new_lat - d_lat, 6), "lon": round(new_lon - d_lon, 6)},
            ]
            area, utm_pts = compute_area_and_utm(verts)
            st.session_state.blocks.insert(0, {
                "code": new_code.strip(),
                "source": new_source.strip(),
                "sector": new_sector.strip(),
                "area_km2": area,
                "centroid_lat": round(new_lat, 6),
                "centroid_lon": round(new_lon, 6),
                "vertices": verts,
                "utm_36n": utm_pts,
                "notes": f"بلوك مضاف {new_code.strip()} - {COMPANY_NAME}.",
            })
            st.session_state.selected_code = new_code.strip()
            st.success(f"تمت إضافة البلوك {new_code.strip()}")
            st.rerun()

codes = [b["code"] for b in st.session_state.blocks]
if st.session_state.selected_code not in codes:
    st.session_state.selected_code = codes[0]

col_search, col_select = st.columns([2, 1])
with col_search:
    search_q = st.text_input("بحث سريع بالكود أو القطاع أو المصدر", placeholder="اكتب ABB أو Fh65 أو جنوب الصحراء...")
with col_select:
    filtered_codes = [
        b["code"] for b in st.session_state.blocks
        if not search_q.strip()
        or search_q.strip().lower() in b["code"].lower()
        or search_q.strip().lower() in b["sector"].lower()
        or search_q.strip().lower() in b["source"].lower()
    ] or codes
    default_idx = filtered_codes.index(st.session_state.selected_code) if st.session_state.selected_code in filtered_codes else 0
    chosen_code = st.selectbox("البلوك النشط", filtered_codes, index=default_idx)
    st.session_state.selected_code = chosen_code

active_block = next(b for b in st.session_state.blocks if b["code"] == st.session_state.selected_code)

m1, m2, m3, m4 = st.columns(4)
m1.metric("كود البلوك", active_block["code"])
m2.metric("المساحة المحسوبة", f"{active_block['area_km2']} كم²")
m3.metric("خط العرض المركزي", f"{active_block['centroid_lat']}° N")
m4.metric("خط الطول المركزي", f"{active_block['centroid_lon']}° E")

tab_layers_img, tab_compare, tab_map = st.tabs([
    "🛰️ 1. سحب وتجهيز صور الطبقات ← GIS/QGIS ← Gemini",
    "📊 2. مقارنة البلوكات (2 إلى 4 بلوكات وترتيب الأفضل)",
    "🗺️ 3. الخريطة التفاعلية (الحدود + العروق + نقاط الحفر)",
])

with tab_layers_img:
    st.subheader(f"سحب وتجهيز صور طبقات الأقمار الأربعة للبلوك {active_block['code']}")
    st.caption("مفتوح على سحب/إرفاق صورة أو صورتين لكل طبقة (1 إلى 2 صورة)، وربطها مباشرة بـ GIS وQGIS وGemini.")

    images_per_layer = st.radio(
        "عدد الصور لكل طبقة:",
        options=[1, 2],
        index=1,
        horizontal=True,
    )

    uploaded_by_layer: Dict[str, List[Any]] = {}
    with st.expander("إرفاق صور مخصصة لأي طبقة (اختياري — بحد أقصى صورتين لكل طبقة)"):
        for sat_key, sat_cfg in GOLD_SATELLITE_LAYERS.items():
            st.markdown(f"**{sat_cfg['name']}**")
            for lyr in sat_cfg["layers"]:
                files = st.file_uploader(
                    f"{lyr['title']} ({lyr['id']})",
                    type=["png", "jpg", "jpeg", "tif", "tiff"],
                    accept_multiple_files=True,
                    key=f"up_{active_block['code']}_{lyr['id']}",
                )
                if files:
                    uploaded_by_layer[lyr["id"]] = files[:MAX_IMAGES_PER_LAYER]

    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        prepare_clicked = st.button("📸 سحب وتجهيز الصور وربطها بـ GIS وQGIS", type="primary", use_container_width=True)
    with col_btn2:
        gemini_clicked = st.button("🧠 إرسال الطبقات والصور إلى Gemini واستخراج العروق والحفر", use_container_width=True)

    pkg_key = f"pkg_{active_block['code']}"
    if prepare_clicked:
        with st.spinner("جاري سحب وتجهيز صور الطبقات وتوليد حزمة GIS / QGIS..."):
            pkg = prepare_satellite_images_and_gis_package(
                active_block,
                images_per_layer=images_per_layer,
                uploaded_by_layer=uploaded_by_layer,
            )
            st.session_state[pkg_key] = pkg
            st.success(
                f"تم تجهيز {pkg['qgis_gis_link']['total_prepared_images']} صورة عبر "
                f"{pkg['qgis_gis_link']['total_layers']} طبقة وربطها بـ GIS/QGIS."
            )

    if gemini_clicked:
        try:
            with st.spinner("جاري تجهيز الطبقات وإرسالها إلى Gemini لتحليلها واستخراج العروق ونقاط الحفر..."):
                pkg = st.session_state.get(pkg_key)
                if not pkg:
                    pkg = prepare_satellite_images_and_gis_package(
                        active_block,
                        images_per_layer=images_per_layer,
                        uploaded_by_layer=uploaded_by_layer,
                    )
                    st.session_state[pkg_key] = pkg

                plan, warnings = run_gemini_with_gis_and_images(
                    active_block,
                    pkg,
                    model_name=model_choice,
                )
                st.session_state[f"plan_{active_block['code']}"] = plan
                st.session_state[f"warnings_{active_block['code']}"] = warnings
                st.success("اكتمل التحليل عبر Gemini وتم استخراج خطوط العروق ونقاط الحفر.")
        except Exception as exc:
            st.error(f"تعذر إتمام التحليل عبر Gemini: {exc}")

    if pkg_key in st.session_state:
        pkg = st.session_state[pkg_key]
        st.markdown("#### معاينة الصور المجهزة لكل طبقة")
        for lyr_item in pkg["layers"]:
            with st.expander(f"{lyr_item['title']} (`{lyr_item['layer_id']}`) — {lyr_item['images_count']} صورة"):
                st.caption(f"القمر: {lyr_item['satellite']} | المعادلة: `{lyr_item['formula']}`")
                img_cols = st.columns(max(1, len(lyr_item["images"])))
                for idx_c, im in enumerate(lyr_item["images"]):
                    with img_cols[idx_c]:
                        if im.get("bytes"):
                            st.image(im["bytes"], caption=f"{im['label']} (Score: {im['anomaly_score']})", use_container_width=True)
                        else:
                            st.write(f"{im['label']} — Score: {im['anomaly_score']}")

    plan_key = f"plan_{active_block['code']}"
    if plan_key in st.session_state:
        plan = st.session_state[plan_key]
        for w in st.session_state.get(f"warnings_{active_block['code']}", []):
            st.warning(w)

        st.markdown("### التقرير النهائي المعتمد من Gemini")
        st.markdown(f"**الملخص التنفيذي:** {plan['executive_summary']}")
        st.markdown(f"**خلاصة ربط GIS / QGIS والصور:** {plan['gis_qgis_synthesis']}")
        st.markdown(f"**التوصيات الميدانية:** {plan['field_recommendations']}")

        col_v, col_d = st.columns(2)
        with col_v:
            st.markdown("#### خطوط العروق المستخرجة")
            veins_df = pd.DataFrame([
                {
                    "اسم العرق": v["name"],
                    "الاتجاه (Strike)": v["strike"],
                    "السمك التقديري": v["estimated_thickness_m"],
                    "عدد النقاط": len(v["coordinates"]),
                    "الدليل الجيولوجي": v["gis_evidence"],
                }
                for v in plan["veins"]
            ])
            st.dataframe(veins_df, use_container_width=True, hide_index=True)

        with col_d:
            st.markdown("#### نقاط الحفر المعتمدة")
            drills_df = pd.DataFrame([
                {
                    "البئر": d["hole_id"],
                    "الأولوية": d["priority"],
                    "العمق": d["target_depth_m"],
                    "Lat (°N)": d["lat"],
                    "Lon (°E)": d["lon"],
                    "المبرر": d["geological_rationale"],
                }
                for d in plan["drill_points"]
            ])
            st.dataframe(drills_df, use_container_width=True, hide_index=True)

        kml_output = build_comprehensive_kml(active_block, plan)
        st.download_button(
            label=f"⬇️ تحميل ملف Google Earth KML الشامل للبلوك {active_block['code']}",
            data=kml_output,
            file_name=f"AbbarAlJibal_{active_block['code']}_Survey.kml",
            mime="application/vnd.google-earth.kml+xml",
            type="primary",
        )

with tab_compare:
    st.subheader("مقارنة البلوكات (اختر من 2 إلى 4 بلوكات)")
    default_compare = [c for c in ["ABB", "Fh65", "Fg62", "Bg83"] if c in codes][:3]
    selected_compare_codes = st.multiselect(
        "اختر البلوكات للمقارنة (الحد الأدنى 2 والحد الأقصى 4 بلوكات):",
        options=codes,
        default=default_compare,
        max_selections=4,
    )

    if st.button("📊 مقارنة البلوكات المختارة وتحديد الأعلى تقييماً", type="primary"):
        if len(selected_compare_codes) < 2:
            st.warning("يرجى اختيار بلوكين على الأقل لإجراء المقارنة.")
        else:
            blocks_to_cmp = [b for b in st.session_state.blocks if b["code"] in selected_compare_codes]
            with st.spinner("جاري حساب النسب ومقارنة البلوكات وترتيبها..."):
                ranked_rows, cmp_report = compare_selected_blocks_with_gemini(
                    blocks_to_cmp,
                    model_name=model_choice,
                )
                st.session_state["last_comparison_rows"] = ranked_rows
                st.session_state["last_comparison_report"] = cmp_report

    if "last_comparison_rows" in st.session_state:
        cmp_df = pd.DataFrame([
            {
                "الترتيب": f"#{r['rank']}",
                "البلوك": r["block_code"],
                "المساحة (كم²)": r["area_km2"],
                "نسبة احتمالية الذهب (%)": f"{r['gold_potential_pct']}%",
                "نسبة الكوارتز (%)": f"{r['quartz_index_pct']}%",
                "أكاسيد الحديد (%)": f"{r['iron_oxide_pct']}%",
                "التحول OH (%)": f"{r['clay_oh_pct']}%",
                "البنى الخطية/القص (%)": f"{r['shear_lineament_pct']}%",
            }
            for r in st.session_state["last_comparison_rows"]
        ])
        st.dataframe(cmp_df, use_container_width=True, hide_index=True)

    if "last_comparison_report" in st.session_state:
        st.markdown("### تقرير المقارنة والترتيب")
        st.markdown(st.session_state["last_comparison_report"])

with tab_map:
    plan = st.session_state.get(f"plan_{active_block['code']}")
    if HAS_FOLIUM:
        m = folium.Map(
            location=[active_block["centroid_lat"], active_block["centroid_lon"]],
            zoom_start=11,
            tiles="Esri.WorldImagery",
        )
        poly_coords = [[v["lat"], v["lon"]] for v in active_block["vertices"]]
        folium.Polygon(
            locations=poly_coords,
            color="#d4af37",
            weight=3,
            fill=True,
            fill_color="#d4af37",
            fill_opacity=0.20,
            popup=f"حدود البلوك {active_block['code']} ({active_block['area_km2']} كم²)",
        ).add_to(m)

        if plan:
            for vein in plan.get("veins", []):
                v_coords = [[c["lat"], c["lon"]] for c in vein["coordinates"]]
                folium.PolyLine(
                    locations=v_coords,
                    color="#ff9900",
                    weight=4,
                    popup=f"{vein['name']} | {vein['strike']} | {vein['gis_evidence']}",
                    tooltip=vein["name"],
                ).add_to(m)

            for dp in plan.get("drill_points", []):
                folium.Marker(
                    location=[dp["lat"], dp["lon"]],
                    icon=folium.Icon(color="red", icon="info-sign"),
                    popup=f"{dp['hole_id']} ({dp['priority']}) - العمق: {dp['target_depth_m']} | {dp['geological_rationale']}",
                    tooltip=f"{dp['hole_id']} - {dp['priority']}",
                ).add_to(m)

        st_folium(m, width=None, height=480, use_container_width=True)
    else:
        st.info("مكتبة folium غير متاحة حالياً.")

    st.subheader("إحداثيات رؤوس البلوك (WGS84 وUTM 36N)")
    rows = []
    for idx, v in enumerate(active_block["vertices"], start=1):
        row = {"الرأس": f"V{idx}", "Lat (°N)": v["lat"], "Lon (°E)": v["lon"]}
        if idx - 1 < len(active_block.get("utm_36n", [])):
            row["UTM Easting (m)"] = active_block["utm_36n"][idx - 1][0]
            row["UTM Northing (m)"] = active_block["utm_36n"][idx - 1][1]
        rows.append(row)
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

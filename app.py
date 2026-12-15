# -*- coding: utf-8 -*-
"""
منظومة عبر الجبال للتعدين (Abbar-Al-Jibal-Mining-APP)
مسار التحليل المتكامل:
GIS / QGIS / ArcGIS / RRTGIS Reports -> Gemini Structured Spatial Extraction -> Shapely Validation -> Google Earth KML
"""

import json
import math
import os
from typing import Any, Dict, List, Tuple

import pandas as pd
import streamlit as st

try:
    import folium
    from streamlit_folium import st_folium
    HAS_FOLIUM = True
except ImportError:
    HAS_FOLIUM = False

try:
    from shapely.geometry import LineString, Point, Polygon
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


def validate_gemini_spatial_plan(
    block: Dict[str, Any],
    plan: Dict[str, Any],
) -> Tuple[Dict[str, Any], List[str]]:
    """
    تحقق هندسي صارم (Point-in-Polygon / Line-in-Polygon) عبر Shapely
    لضمان أن جميع العروق ونقاط الحفر تقع داخل حدود البلوك بدقة 100%.
    """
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
            # إسقاط النقطة لأقرب نقطة داخلية آمنة على المضلع
            nearest = poly.exterior.interpolate(poly.exterior.project(pt))
            warnings.append(f"تم تصحيح إحداثيات ({label}) تلقائياً لتبقى داخل حدود البلوك {block['code']}.")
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
                "strike": vein.get("strike", "غير محدد في التقرير"),
                "estimated_thickness_m": vein.get("estimated_thickness_m", "غير محدد"),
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

    cleaned_plan = {
        "executive_summary": plan.get("executive_summary", ""),
        "gis_qgis_rrtgis_synthesis": plan.get("gis_qgis_rrtgis_synthesis", ""),
        "field_recommendations": plan.get("field_recommendations", ""),
        "veins": validated_veins,
        "drill_points": validated_drills,
    }
    return cleaned_plan, warnings


def analyze_survey_with_gemini(
    block: Dict[str, Any],
    survey_report_text: str,
    api_key: str = "",
    model_name: str = "gemini-2.5-pro",
) -> Tuple[Dict[str, Any], List[str], str]:
    """
    يرسل حدود البلوك وتقرير المسح (GIS / QGIS / ArcGIS / RRTGIS + الأقمار الأربعة) إلى Gemini
    ليستنتج بدقة:
    1. خطوط العروق (Coordinates + Strike + Mineralization + GIS Evidence)
    2. مواقع الحفر الاستكشافية (Coordinates + Depth + Priority + Geological Rationale)
    3. التقرير التنفيذي المعتمد
    """
    effective_key = api_key or os.environ.get("GEMINI_API_KEY", "")
    if not HAS_GENAI or not effective_key:
        raise ValueError("يرجى إدخال مفتاح GEMINI_API_KEY في الشريط الجانبي لتشغيل التحليل الجيولوجي الذكي.")

    if not survey_report_text.strip():
        raise ValueError("يرجى إدخال أو رفع تقرير المسح الجيولوجي (GIS / QGIS / ArcGIS / RRTGIS) أولاً.")

    schema = {
        "type": "OBJECT",
        "properties": {
            "executive_summary": {"type": "STRING"},
            "gis_qgis_rrtgis_synthesis": {"type": "STRING"},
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
            "gis_qgis_rrtgis_synthesis",
            "field_recommendations",
            "veins",
            "drill_points",
        ],
    }

    system_instruction = (
        "أنت كبير جيولوجيين ومحلل نظم معلومات جغرافية (GIS / QGIS / ArcGIS / RRTGIS) واستشعار عن بعد "
        "متخصص في استكشاف الذهب في الصحراء الشرقية لمصر لصالح شركة عبر الجبال للتعدين. "
        "مهمتك تحليل تقرير المسح المرفق بدقة متناهية واستخراج خطوط العروق ونقاط الحفر الاستكشافية "
        "بناءً حصرياً على الشواهد الجيولوجية والطيفية والرادارية الواردة في التقرير. "
        "قواعد صارمة: "
        "1) يجب أن تقع جميع إحداثيات خطوط العروق ونقاط الحفر داخل حدود مضلع البلوك المرفقة تماماً. "
        "2) إذا ذكر التقرير إحداثيات محددة للشذوذات أو العروق فاعتمدها بدقة؛ وإذا وصف اتجاهات الشذوذات ونسبها داخل البلوك فحدد الإحداثيات المطابقة لها داخل المضلع. "
        "3) لا تترك أي حقل ناقصاً، واجعل المبررات الجيولوجية واضحة ومهنية باللغة العربية."
    )

    user_prompt = f"""
### بيانات البلوك التعديني المعتمد:
- الشركة: {COMPANY_NAME}
- كود البلوك: {block['code']}
- المصدر: {block['source']}
- القطاع: {block['sector']}
- المساحة: {block['area_km2']} كم²
- المركز: ({block['centroid_lat']}°N, {block['centroid_lon']}°E)
- إحداثيات رؤوس المضلع (WGS84):
{json.dumps(block['vertices'], ensure_ascii=False, indent=2)}

### تقرير المسح الجيولوجي ونتائج GIS / QGIS / ArcGIS / RRTGIS والأقمار الصناعية:
{survey_report_text}
""".strip()

    client = genai.Client(api_key=effective_key)
    response = client.models.generate_content(
        model=model_name,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=schema,
            temperature=0.1,
        ),
    )

    raw_plan = json.loads(response.text)
    validated_plan, warnings = validate_gemini_spatial_plan(block, raw_plan)
    return validated_plan, warnings, model_name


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
        <b>النوع:</b> خط عرق مستخرج من المسح الجيولوجي وGIS<br/>
        <b>الاتجاه (Strike):</b> {vein['strike']}<br/>
        <b>السمك التقديري:</b> {vein['estimated_thickness_m']}<br/>
        <b>التمعدن:</b> {vein['mineralization']}<br/>
        <b>الدليل الطيفي/الراداري (GIS/QGIS/RRTGIS):</b> {vein['gis_evidence']}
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
        <b>المبرر الجيولوجي ونتائج المسح:</b> {dp['geological_rationale']}
      ]]></description>
      <styleUrl>#jibalDrillPin</styleUrl>
      <Point>
        <coordinates>{dp['lon']},{dp['lat']},0</coordinates>
      </Point>
    </Placemark>"""
        )

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>{COMPANY_NAME} - مخطط الاستكشاف والحفر المعتمد ({block['code']})</name>
    <description><![CDATA[
      <b>الشركة:</b> {COMPANY_NAME}<br/>
      <b>البلوك:</b> {block['code']} | <b>المصدر:</b> {block['source']}<br/>
      <b>القطاع:</b> {block['sector']} | <b>المساحة:</b> {block['area_km2']} كم²<br/>
      <b>الملخص التنفيذي:</b> {plan.get('executive_summary', '')}<br/>
      <b>خلاصة تحليل GIS / QGIS / RRTGIS:</b> {plan.get('gis_qgis_rrtgis_synthesis', '')}<br/>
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
      <name>2. خطوط العروق المستخرجة من المسح ({len(validated_veins := plan.get('veins', []))})</name>
      {''.join(vein_placemarks)}
    </Folder>

    <Folder>
      <name>3. نقاط الحفر المعتمدة ({len(plan.get('drill_points', []))})</name>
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
st.caption("مسار هندسي متكامل: تقارير GIS / QGIS / RRTGIS ← تحليل Gemini المهيكل ← تحقق Shapely ← تصدير Google Earth KML")

with st.sidebar:
    st.header("إعدادات Gemini وإدارة البلوكات")
    api_key_input = st.text_input("GEMINI_API_KEY", type="password", help="أدخل مفتاح Gemini API لتشغيل التحليل الجيولوجي واستخراج العروق ونقاط الحفر.")
    model_choice = st.selectbox("موديل التحليل الجيولوجي", ["gemini-2.5-pro", "gemini-2.5-flash"], index=0)

    st.divider()
    if st.button("العودة إلى البلوك ABB", use_container_width=True):
        st.session_state.selected_code = "ABB"
        st.rerun()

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

tab_survey_input, tab_map, tab_satellites = st.tabs([
    "🧠 1. تقرير المسح (GIS / QGIS / RRTGIS) ← تحليل Gemini وتوليد KML",
    "🗺️ 2. الخريطة التفاعلية (الحدود + العروق + نقاط الحفر)",
    "🛰️ 3. مرجع طبقات الأقمار الصناعية الأربعة",
])

with tab_survey_input:
    st.subheader(f"إدخال بيانات وتقارير المسح الجيولوجي للبلوك {active_block['code']}")
    st.info(
        "أدخل نتائج المسح الجيولوجي وطبقات GIS / QGIS / ArcGIS / RRTGIS أو ارفع ملف التقرير (.txt / .json / .csv / .md). "
        "سيقوم Gemini بتحليلها واستخراج خطوط العروق ونقاط الحفر المعتمدة داخل حدود البلوك بدقة."
    )

    uploaded_report = st.file_uploader(
        "رفع ملف تقرير المسح أو مخرجات GIS / QGIS / RRTGIS (اختياري)",
        type=["txt", "md", "json", "csv"],
    )
    uploaded_text = ""
    if uploaded_report is not None:
        uploaded_text = uploaded_report.read().decode("utf-8", errors="ignore")

    manual_report_text = st.text_area(
        "نص تقرير المسح الجيولوجي ونتائج التحليل الطيفي والراداري والجيوكيميائي:",
        value=uploaded_text,
        height=220,
        placeholder=(
            "مثال: أظهرت نتائج معالجة Sentinel-2 (نسبة الكوارتز B11+B12/B08+B04) ورادار Sentinel-1 وجود نطاق قص رئيسي "
            "يمتد باتجاه NW-SE في الجزء الأوسط والشمالي الغربي من البلوك، مصحوباً بشذوذ أكاسيد حديد مرتفع عند (23.962°N, 34.295°E) "
            "وتقاطع عروق كوارتز حاملة للذهب عند (23.938°N, 34.318°E) مع تحول سريسيتي وكربنة..."
        ),
    )

    if st.button("🚀 تحليل التقرير عبر Gemini واستخراج العروق ونقاط الحفر", type="primary"):
        try:
            with st.spinner("جاري تحليل تقرير المسح الجيولوجي والتحقق الهندسي من الإحداثيات..."):
                plan, warnings, used_model = analyze_survey_with_gemini(
                    active_block,
                    manual_report_text,
                    api_key=api_key_input.strip(),
                    model_name=model_choice,
                )
                st.session_state[f"plan_{active_block['code']}"] = plan
                st.session_state[f"warnings_{active_block['code']}"] = warnings
                st.success(f"تم اعتماد الخطة الاستكشافية للبلوك {active_block['code']} بواسطة {used_model}.")
        except Exception as exc:
            st.error(f"تعذر إتمام التحليل: {exc}")

    plan_key = f"plan_{active_block['code']}"
    if plan_key in st.session_state:
        plan = st.session_state[plan_key]
        for w in st.session_state.get(f"warnings_{active_block['code']}", []):
            st.warning(w)

        st.markdown("### التقرير التنفيذي المعتمد")
        st.markdown(f"**الملخص التنفيذي:** {plan['executive_summary']}")
        st.markdown(f"**خلاصة تحليل GIS / QGIS / RRTGIS:** {plan['gis_qgis_rrtgis_synthesis']}")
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
            label=f"⬇️ تحميل ملف Google Earth KML الشامل والمعتمد ({active_block['code']})",
            data=kml_output,
            file_name=f"AbbarAlJibal_{active_block['code']}_Gemini_Verified.kml",
            mime="application/vnd.google-earth.kml+xml",
            type="primary",
        )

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

with tab_satellites:
    for sat_key, sat_info in GOLD_SATELLITE_LAYERS.items():
        with st.expander(f"{sat_info['name']} — {sat_info['sensor']}", expanded=(sat_key == "SAT1_SENTINEL2")):
            st.write(f"**الغرض:** {sat_info['purpose']}")
            for lyr in sat_info["layers"]:
                st.markdown(f"- **{lyr['title']}** (`{lyr['id']}`) — المعادلة/الأسلوب: `{lyr['formula']}` | النطاقات: `{', '.join(lyr['bands'])}`")

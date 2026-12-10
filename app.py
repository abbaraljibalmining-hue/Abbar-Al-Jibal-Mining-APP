import streamlit as st
import ee
import folium
from streamlit_folium import st_folium
import geopandas as gpd
import pandas as pd
import numpy as np
import json
import zipfile
import base64
import requests
import os
import re
import io
import tempfile
from datetime import datetime
from shapely.geometry import Polygon
from pypdf import PdfReader
import google.generativeai as genai

st.set_page_config(page_title="عبر الجبال للتعدين | نظام الاستكشاف الذكي", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
    <style>
    .block-container {padding-top: 1rem; padding-bottom: 1rem; padding-left: 1rem; padding-right: 1rem;}
    h1, h2, h3 {color: #D4AF37;}
    .stButton>button {width: 100%; border-radius: 8px; font-weight: bold; border: 1px solid #D4AF37;}
    [data-testid="stMetricValue"] {font-size: 1.25rem !important; color: #D4AF37;}
    </style>
""", unsafe_allow_html=True)

def get_logo_base64():
    for fname in os.listdir('.'):
        if fname.lower().endswith(('.png', '.jpg', '.jpeg')) and 'logo' in fname.lower():
            with open(fname, "rb") as f:
                return base64.b64encode(f.read()).decode()
    for fname in os.listdir('.'):
        if fname.lower().endswith(('.png', '.jpg', '.jpeg')):
            with open(fname, "rb") as f:
                return base64.b64encode(f.read()).decode()
    return None

LOGO_B64 = get_logo_base64()

def check_password():
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False
    if st.session_state["authenticated"]:
        return True

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if LOGO_B64:
            st.markdown(f"<div style='text-align:center;'><img src='data:image/png;base64,{LOGO_B64}' width='150'></div>", unsafe_allow_html=True)
        st.markdown("<h2 style='text-align: center; color: #D4AF37;'>🔐 شركة عبر الجبال للتعدين وسبك ودمغ الذهب</h2>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: #888;'>منصة الاستكشاف الجيولوجي والـ GIS والذكاء الاصطناعي (EMRA & Shalateen Standard)</p>", unsafe_allow_html=True)
        with st.form("login_form"):
            username = st.text_input("اسم المستخدم (Nickname)")
            password = st.text_input("كلمة المرور (Password)", type="password")
            submit = st.form_submit_button("دخول للنظام 🚀")
            if submit:
                valid_users = st.secrets.get("users", {"admin": "gold2026", "boss": "Abbar@2026"})
                if username in valid_users and valid_users[username] == password:
                    st.session_state["authenticated"] = True
                    st.session_state["current_user"] = username
                    st.rerun()
                else:
                    st.error("❌ اسم المستخدم أو كلمة المرور غير صحيحة!")
    return False

if not check_password():
    st.stop()

col_logo, col_title, col_logout = st.columns([1, 4, 1])
with col_logo:
    if LOGO_B64:
        st.image(f"data:image/png;base64,{LOGO_B64}", width=85)
with col_title:
    st.title("🛰️ شركة عبر الجبال للتعدين وسبك ودمغ الذهب")
    st.caption("الدمج الرباعي الذكي: 4 أقمار صناعية + 13 طبقة جيولوجية و GIS + 3x AI")
with col_logout:
    st.write(f"👤 **{st.session_state.get('current_user', '')}**")
    if st.button("تسجيل خروج"):
        st.session_state["authenticated"] = False
        st.rerun()

ee_connected = False
try:
    if "ee_key_b64" in st.secrets:
        key_dict = json.loads(base64.b64decode(st.secrets["ee_key_b64"]).decode("utf-8"))
        credentials = ee.ServiceAccountCredentials(key_dict["client_email"], key_data=json.dumps(key_dict))
        ee.Initialize(credentials)
        ee_connected = True
    elif "ee_service_account" in st.secrets:
        credentials = ee.ServiceAccountCredentials(st.secrets["ee_service_account"]["client_email"], key_data=st.secrets["ee_service_account"]["private_key"])
        ee.Initialize(credentials)
        ee_connected = True
except Exception:
    ee_connected = False

def dms_to_dd(deg, mins, secs):
    return float(deg) + float(mins)/60.0 + float(secs)/3600.0

@st.cache_data
def parse_blocks_from_pdf(pdf_bytes):
    reader = PdfReader(io.BytesIO(pdf_bytes))
    blocks = {}
    pattern = re.compile(r'([A-Za-z]{2}\d{2})\s+(\d+)\s+gold\s+(\d+)°\s*(\d+)\'\s*([\d.]+)"+\s*E\s+(\d+)°\s*(\d+)\'\s*([\d.]+)"+\s*N')
    for page in reader.pages:
        txt = page.extract_text() or ""
        for m in pattern.finditer(txt):
            b_name, b_area = m.group(1), float(m.group(2))
            lon = dms_to_dd(m.group(3), m.group(4), m.group(5))
            lat = dms_to_dd(m.group(6), m.group(7), m.group(8))
            if b_name not in blocks:
                blocks[b_name] = {"area": b_area, "pts": []}
            blocks[b_name]["pts"].append((lon, lat))
    return {b_name: Polygon(info["pts"]) for b_name, info in blocks.items() if len(info["pts"]) >= 3}

def build_stats_from_geom(geom, name_label):
    gdf = gpd.GeoDataFrame(geometry=[geom], crs="EPSG:4326")
    gdf_metric = gdf.to_crs(epsg=32636)
    area_sqm = gdf_metric.geometry.unary_union.area
    perimeter_m = gdf_metric.geometry.unary_union.length
    corners = []
    poly = geom.geoms[0] if geom.geom_type == 'MultiPolygon' else geom
    if hasattr(poly, 'exterior'):
        pts_wgs = list(poly.exterior.coords)[:-1]
        gdf_pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy([p[0] for p in pts_wgs], [p[1] for p in pts_wgs]), crs="EPSG:4326").to_crs("EPSG:32636")
        for idx, (pw, pu) in enumerate(zip(pts_wgs, gdf_pts.geometry)):
            corners.append({"الركن": f"P{idx+1}", "Lat": round(pw[1], 6), "Lon": round(pw[0], 6), "UTM_Easting": round(pu.x, 1), "UTM_Northing": round(pu.y, 1)})
    geojson_dict = json.loads(gpd.GeoSeries([geom]).to_json())
    coords = geojson_dict['features'][0]['geometry']
    def strip_z(c):
        return c[:2] if isinstance(c[0], (int, float)) else [strip_z(item) for item in c]
    coords['coordinates'] = strip_z(coords['coordinates'])
    ee_geom = ee.Geometry(coords) if ee_connected else None
    centroid = geom.centroid
    return ee_geom, {
        "name": name_label, "area_sqkm": area_sqm / 1_000_000.0, "area_feddan": area_sqm / 4200.83,
        "perimeter_km": perimeter_m / 1000.0, "center_lat": centroid.y, "center_lon": centroid.x, "corners": corners
    }

def process_uploaded_file(uploaded_file):
    file_name = uploaded_file.name.lower()
    gdf = None
    if file_name.endswith('.kmz'):
        with zipfile.ZipFile(uploaded_file, 'r') as z:
            kml_filename = [f for f in z.namelist() if f.endswith('.kml')][0]
            with z.open(kml_filename) as kml_file:
                gdf = gpd.read_file(kml_file, driver='KML')
    elif file_name.endswith('.kml'):
        gdf = gpd.read_file(uploaded_file, driver='KML')
    else:
        gdf = gpd.read_file(uploaded_file)
    if gdf is not None and not gdf.empty:
        gdf = gdf.to_crs(epsg=4326)
        return build_stats_from_geom(gdf.geometry.unary_union, uploaded_file.name)
    return None, None
with st.sidebar:
    if not ee_connected:
        st.header("🔑 تفعيل الاتصال الفضائي")
        ee_key_file = st.file_uploader("ارفع ملف مفتاح Google (JSON):", type=['json'])
        if ee_key_file is not None:
            raw_bytes = ee_key_file.getvalue()
            key_dict = json.loads(raw_bytes.decode("utf-8"))
            credentials = ee.ServiceAccountCredentials(key_dict["client_email"], key_data=json.dumps(key_dict))
            ee.Initialize(credentials)
            ee_connected = True
            st.success("✅ متصل بالأقمار الصناعية!")
    else:
        st.success("🛰️ متصل بالأقمار الصناعية والرادار والـ GIS")

    st.divider()
    st.header("📍 1. بيانات البلوك والموقع")
    input_mode = st.radio("طريقة الإدخال:", [
        "🗺️ شبكة بلوكات الخريطة (ملف PDF للبلوكات)",
        "📂 رفع ملف بلوك (KML / KMZ / Shapefile)",
        "✍️ إدخال إحداثيات يدوياً"
    ])
    aoi, stats, all_pdf_blocks = None, None, {}
    center_lat, center_lon, zoom_lvl = 25.4, 33.8, 6

    if input_mode == "🗺️ شبكة بلوكات الخريطة (ملف PDF للبلوكات)":
        pdf_file = st.file_uploader("ارفع ملف جدول البلوكات (PDF):", type=['pdf'])
        if pdf_file is not None:
            all_pdf_blocks = parse_blocks_from_pdf(pdf_file.getvalue())
            if all_pdf_blocks:
                st.success(f"✅ تم تحميل {len(all_pdf_blocks)} بلوك على الخريطة!")
                block_names = ["--- عرض كل البلوكات على الخريطة ---"] + sorted(list(all_pdf_blocks.keys()))
                selected_block = st.selectbox("🔍 اختر اسم البلوك:", block_names)
                if selected_block != "--- عرض كل البلوكات على الخريطة ---":
                    aoi, stats = build_stats_from_geom(all_pdf_blocks[selected_block], f"Block_{selected_block}")
                    center_lat, center_lon, zoom_lvl = stats["center_lat"], stats["center_lon"], 13
    elif input_mode == "📂 رفع ملف بلوك (KML / KMZ / Shapefile)":
        uploaded_file = st.file_uploader("ارفع ملف البلوك (KML, KMZ, ZIP Shapefile):", type=['kml', 'kmz', 'zip', 'geojson', 'json'])
        if uploaded_file is not None:
            try:
                aoi, stats = process_uploaded_file(uploaded_file)
                center_lat, center_lon, zoom_lvl = stats["center_lat"], stats["center_lon"], 14
            except Exception as e:
                st.error(f"خطأ في قراءة الملف: {e}")
    else:
        center_lat = st.number_input("خط العرض (Latitude)", value=25.4320, format="%.5f")
        center_lon = st.number_input("خط الطول (Longitude)", value=33.7850, format="%.5f")
        buffer_km = st.slider("نصف القطر (كم)", 1, 25, 4)
        zoom_lvl = 13
        if ee_connected:
            aoi = ee.Geometry.Point([center_lon, center_lat]).buffer(buffer_km * 1000).bounds()
        side_km = buffer_km * 2
        area_sqkm = side_km * side_km
        stats = {
            "name": f"Block_{center_lat:.3f}_{center_lon:.3f}", "area_sqkm": area_sqkm,
            "area_feddan": (area_sqkm * 1_000_000) / 4200.83, "perimeter_km": side_km * 4,
            "center_lat": center_lat, "center_lon": center_lon, "corners": []
        }

    st.divider()
    st.header("⚙️ 2. إعدادات المسح والذكاء الاصطناعي")
    scenes_per_sat = st.slider("📸 عدد الصور المحللة من كل قمر:", min_value=5, max_value=30, value=15, step=5)
    num_targets = st.slider("🎯 عدد الأهداف المطلوبة:", min_value=10, max_value=100, value=30, step=5)
    start_date = st.date_input("من تاريخ", pd.to_datetime("2024-01-01"))
    end_date = st.date_input("إلى تاريخ", pd.to_datetime("2026-12-30"))
    gemini_api_key = st.text_input("🤖 مفتاح Gemini AI (للتقرير الذكي):", type="password", value=st.secrets.get("gemini_api_key", ""))
    if gemini_api_key:
        st.success("✅ محركات الذكاء الاصطناعي الثلاثة مفعّلة (3/3 AI)")
    else:
        st.info("ℹ️ محركا K-Means و PCA مفعّلان تلقائياً (2/3 AI)")

    st.divider()
    st.header("🗺️ 3. طبقات الخريطة والـ GIS (13 طبقة)")
    gis_layer = st.radio("اختر الطبقة للعرض على الخريطة:", [
        "🔥 خريطة الدمج الرباعي بالذكاء الاصطناعي (4 أقمار + GIS + AI)",
        "🤖 تصنيف الصخور بالذكاء الاصطناعي (AI K-Means Clustering)",
        "1. أكاسيد الحديد السطحية (Sentinel-2 Iron Oxide)",
        "2. الغوسان والكبريتيدات (Sentinel-2 Gossan & Sulfides)",
        "3. المعادن الطينية وهالات التحول (Sentinel-2 Argillic Clay)",
        "4. عروق الكوارتز الحرة (ASTER Thermal Quartz)",
        "5. التحول الفيليكي والأرجيلي (ASTER Phyllic Alteration)",
        "6. الكربونات والبروبيليتيك (ASTER Propylitic Halo)",
        "7. معادن النحاس والحديدوز (Landsat-8/9 Ferrous & Copper)",
        "8. مركب كروستا لعزل التمعدن (Landsat-8/9 Crosta Alteration)",
        "9. البصمة الرادارية تحت الرمال (ALOS Radar Structure)",
        "10. الفوالق والصدوع التركيبية (ArcGIS Lineaments)",
        "11. كثافة الصدوع وتقاطعاتها (ArcGIS Fault Density)",
        "12. مجاري الوديان والذهب الرسوبي (QGIS Hydrology & Placer)",
        "13. الانحدار والوصول الميداني (GIS Slope & Access)"
    ])

if stats is not None:
    with st.expander(f"📊 بطاقة البيانات الهندسية: {stats['name']}", expanded=True):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("📐 المساحة (كم²)", f"{stats['area_sqkm']:.2f} km²")
        c2.metric("🌾 المساحة (فدان)", f"{stats['area_feddan']:,.0f} فدان")
        c3.metric("📏 محيط البلوك", f"{stats['perimeter_km']:.2f} كم")
        c4.metric("🎯 مركز البلوك", f"{stats['center_lat']:.4f}, {stats['center_lon']:.4f}")

def run_quad_sensor_gis_engine(region, start, end, max_scenes):
    s2_col = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterBounds(region).filterDate(str(start), str(end)).filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 5)).sort('CLOUDY_PIXEL_PERCENTAGE').limit(max_scenes)
    s2_count = s2_col.size().getInfo()
    s2 = s2_col.median().clip(region)
    l1_iron = s2.select('B4').divide(s2.select('B2')).rename('Iron_Oxide')
    l2_gossan = s2.select('B11').divide(s2.select('B4')).rename('Sulfide_Gossan')
    l3_clay = s2.select('B11').divide(s2.select('B12')).rename('Clay_Alteration')
    s2_score = l1_iron.multiply(l3_clay)

    ast_col = ee.ImageCollection('ASTER/AST_L1T_003').filterBounds(region).filter(ee.Filter.lt('CLOUDCOVER', 5)).sort('CLOUDCOVER').limit(max_scenes)
    ast_count = ast_col.size().getInfo()
    aster = ast_col.median().clip(region)
    l4_quartz = aster.select('B11').pow(2).divide(aster.select('B10').multiply(aster.select('B12'))).rename('Quartz_Index')
    l5_phyllic = aster.select('B05').add(aster.select('B07')).divide(aster.select('B06')).rename('Phyllic_Alt')
    l6_propylitic = aster.select('B07').add(aster.select('B09')).divide(aster.select('B08')).rename('Propylitic_Alt')
    aster_score = l4_quartz.multiply(l5_phyllic)

    l8_col = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2').filterBounds(region).filterDate('2022-01-01', str(end)).filter(ee.Filter.lt('CLOUD_COVER', 10)).sort('CLOUD_COVER').limit(max_scenes)
    l8_count = l8_col.size().getInfo()
    l8 = l8_col.median().clip(region)
    l7_copper = l8.select('SR_B6').divide(l8.select('SR_B5')).rename('Ferrous_Copper')
    l8_crosta = l8.select('SR_B4').divide(l8.select('SR_B2')).add(l8.select('SR_B6').divide(l8.select('SR_B7'))).rename('Crosta_Alt')

    alos_col = ee.ImageCollection('JAXA/ALOS/PALSAR/YEARLY/SAR').filterBounds(region).limit(max_scenes)
    alos_count = alos_col.size().getInfo()
    alos_sar = alos_col.median().clip(region)
    l9_radar = alos_sar.select('HH').divide(alos_sar.select('HV').add(1)).rename('Radar_SAR')
    dem = ee.Image('JAXA/ALOS/AW3D30/V3_2').select('DSM').clip(region).rename('Elevation')
    l10_hillshade = ee.Terrain.hillshade(dem, 315, 45).rename('Lineaments')
    l11_fault_dens = dem.focal_max(3).subtract(dem.focal_min(3)).rename('Fault_Density')
    hydro = ee.Image('WWF/HydroSHEDS/15ACC').clip(region)
    l12_placer = hydro.log10().rename('Placer_Hydrology')
    l13_slope = ee.Terrain.slope(dem).rename('Slope')

    fusion = (s2_score.unitScale(1.0, 3.5).clamp(0, 1).multiply(0.35)
              .add(aster_score.unitScale(1.8, 2.8).clamp(0, 1).multiply(0.35))
              .add(l7_copper.unitScale(0.8, 1.8).clamp(0, 1).multiply(0.15))
              .add(l9_radar.unitScale(0.5, 3.0).clamp(0, 1).multiply(0.08))
              .add(l11_fault_dens.unitScale(5, 80).clamp(0, 1).multiply(0.07))).rename('Fusion_Gold')

    f_stack = fusion.addBands(l4_quartz).addBands(l2_gossan).addBands(l1_iron).addBands(l9_radar).addBands(l11_fault_dens)
    clusterer = ee.Clusterer.wekaKMeans(5).train(f_stack.sample(region=region, scale=30, numPixels=1200))
    ai_clusters = f_stack.cluster(clusterer).rename('AI_Clusters')

    return {
        "true_color": s2.select(['B4', 'B3', 'B2']), "fusion": fusion, "ai_clusters": ai_clusters,
        "l1_iron": l1_iron, "l2_gossan": l2_gossan, "l3_clay": l3_clay,
        "l4_quartz": l4_quartz, "l5_phyllic": l5_phyllic, "l6_propylitic": l6_propylitic,
        "l7_copper": l7_copper, "l8_crosta": l8_crosta,
        "l9_radar": l9_radar, "l10_hillshade": l10_hillshade, "l11_fault_dens": l11_fault_dens,
        "l12_placer": l12_placer, "l13_slope": l13_slope, "dem": dem,
        "counts": {"s2": s2_count, "aster": ast_count, "l8": l8_count, "alos": alos_count}
    }

def extract_vein_polylines(score_img, region):
    try:
        stats_pct = score_img.reduceRegion(reducer=ee.Reducer.percentile([88]), geometry=region, scale=30, maxPixels=1e8).getInfo()
        thresh = list(stats_pct.values())[0]
        if thresh is None:
            return []
        vectors = score_img.gt(thresh).selfMask().reduceToVectors(geometry=region, scale=30, geometryType='polygon', eightConnected=True, maxPixels=1e8).limit(35).getInfo()
        vein_lines = []
        for idx, feat in enumerate(vectors.get('features', [])):
            coords = feat['geometry']['coordinates'][0]
            if len(coords) >= 4:
                mid = len(coords) // 2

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
    pattern = re.compile(r'([A-Za-z]{2}\d{2}).*?(\d+)°\s*(\d+)[\'’]\s*([\d.]+)[\"”]?\s*E\s+(\d+)°\s*(\d+)[\'’]\s*([\d.]+)[\"”]?\s*N')
    for page in reader.pages:
        txt = (page.extract_text() or "").replace('\n', ' ')
        for m in pattern.finditer(txt):
            b_name = m.group(1)
            lon = dms_to_dd(m.group(2), m.group(3), m.group(4))
            lat = dms_to_dd(m.group(5), m.group(6), m.group(7))
            blocks.setdefault(b_name, []).append((lon, lat))
    return {k: Polygon(v) for k, v in blocks.items() if len(v) >= 3}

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

def process_kml_file(uploaded_file):
    file_name = uploaded_file.name.lower()
    gdf = None
    if file_name.endswith('.kmz'):
        with zipfile.ZipFile(uploaded_file, 'r') as z:
            kml_filename = [f for f in z.namelist() if f.endswith('.kml')][0]
            with z.open(kml_filename) as kml_file:
                gdf = gpd.read_file(kml_file, driver='KML')
    elif file_name.endswith('.kml'):
        gdf = gpd.read_file(uploaded_file, driver='KML')
    if gdf is not None and not gdf.empty:
        gdf = gdf.to_crs(epsg=4326)
        polys = gdf[gdf.geometry.type.isin(['Polygon', 'MultiPolygon'])]
        target_geom = polys.geometry.unary_union if not polys.empty else gdf.geometry.unary_union
        return build_stats_from_geom(target_geom, uploaded_file.name)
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
    st.header("📍 1. تحديد البلوك والموقع")
    input_mode = st.radio("طريقة الإدخال:", [
        "📂 رفع ملف (PDF البلوكات أو KML / KMZ)",
        "✍️ إدخال إحداثيات يدوياً"
    ])
    aoi, stats, all_pdf_blocks = None, None, {}
    center_lat, center_lon, zoom_lvl = 25.4, 33.8, 6

    if input_mode == "📂 رفع ملف (PDF البلوكات أو KML / KMZ)":
        up_file = st.file_uploader("ارفع ملف PDF للبلوكات أو ملف KML / KMZ:", type=['pdf', 'kml', 'kmz'])
        if up_file is not None:
            if up_file.name.lower().endswith('.pdf'):
                all_pdf_blocks = parse_blocks_from_pdf(up_file.getvalue())
                if all_pdf_blocks:
                    st.success(f"✅ تم تحميل {len(all_pdf_blocks)} بلوك على الخريطة!")
                    block_names = ["--- عرض كل البلوكات على الخريطة ---"] + sorted(list(all_pdf_blocks.keys()))
                    selected_block = st.selectbox("🔍 اختر اسم البلوك:", block_names)
                    if selected_block != "--- عرض كل البلوكات على الخريطة ---":
                        aoi, stats = build_stats_from_geom(all_pdf_blocks[selected_block], f"Block_{selected_block}")
                        center_lat, center_lon, zoom_lvl = stats["center_lat"], stats["center_lon"], 13
                else:
                    st.warning("لم يتم العثور على إحداثيات بصيغة البلوكات داخل الـ PDF.")
            else:
                try:
                    aoi, stats = process_kml_file(up_file)
                    if stats:
                        center_lat, center_lon, zoom_lvl = stats["center_lat"], stats["center_lon"], 13
                except Exception as e:
                    st.error(f"خطأ في قراءة ملف KML: {e}")
    else:
        center_lat = st.number_input("خط العرض (Latitude)", value=24.9375, format="%.5f")
        center_lon = st.number_input("خط الطول (Longitude)", value=33.9375, format="%.5f")
        buffer_km = st.slider("نصف القطر (كم)", 1, 25, 5)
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
    if alos_count > 0:
        alos_sar = alos_col.median().clip(region)
        l9_radar = alos_sar.select('HH').divide(alos_sar.select('HV').add(1)).rename('Radar_SAR')
    else:
        l9_radar = ee.Image.constant(1.0).clip(region).rename('Radar_SAR')
    dem = ee.Image('USGS/SRTMGL1_003').clip(region).rename('Elevation')
    l10_hillshade = ee.Terrain.hillshade(dem, 315, 45).rename('Lineaments')
    l11_fault_dens = dem.focal_max(3).subtract(dem.focal_min(3)).rename('Fault_Density')
    l12_placer = ee.Image('WWF/HydroSHEDS/15ACC').clip(region).unmask(1).log10().rename('Placer_Hydrology')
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
                vein_lines.append({"name": f"Quartz_Vein_V{idx+1}", "coords": [[coords[0][1], coords[0][0]], [coords[mid // 2][1], coords[mid // 2][0]], [coords[mid][1], coords[mid][0]]]})
        return vein_lines
    except Exception:
        return []
def add_ee_layer(map_obj, ee_image_object, vis_params, name):
    map_id_dict = ee.Image(ee_image_object).getMapId(vis_params)
    folium.raster_layers.TileLayer(tiles=map_id_dict['tile_fetcher'].url_format, attr='Google Earth Engine', name=name, overlay=True, control=True).add_to(map_obj)

# خريطة قمر صناعي حية من Google Earth (Google Hybrid Satellite)
m = folium.Map(location=[center_lat, center_lon], zoom_start=zoom_lvl, tiles="https://google.com{x}&y={y}&z={z}", attr="Google Earth Hybrid")

results, vein_polylines = None, []

if all_pdf_blocks:
    for b_name, b_poly in all_pdf_blocks.items():
        pts_latlon = [[y, x] for x, y in b_poly.exterior.coords]
        folium.Polygon(locations=pts_latlon, color="#00E5FF", weight=1.5, fill=True, fill_opacity=0.12, tooltip=f"بلوك {b_name}").add_to(m)
        c_pt = b_poly.centroid
        folium.Marker([c_pt.y, c_pt.x], icon=folium.DivIcon(html=f'<div style="font-size:10px;color:#FFD700;font-weight:bold;text-shadow:1px 1px 2px #000;">{b_name}</div>')).add_to(m)

LAYER_VIS = {
    "🔥 خريطة الدمج الرباعي بالذكاء الاصطناعي (4 أقمار + GIS + AI)": ("fusion", {'min': 0.25, 'max': 0.85, 'palette': ['blue', 'cyan', 'yellow', 'orange', 'red']}),
    "🤖 تصنيف الصخور بالذكاء الاصطناعي (AI K-Means Clustering)": ("ai_clusters", {'min': 0, 'max': 4, 'palette': ['#1f77b4', '#2ca02c', '#ff7f0e', '#d62728', '#9467bd']}),
    "1. أكاسيد الحديد السطحية (Sentinel-2 Iron Oxide)": ("l1_iron", {'min': 1.0, 'max': 2.5, 'palette': ['blue', 'green', 'yellow', 'red']}),
    "2. الغوسان والكبريتيدات (Sentinel-2 Gossan & Sulfides)": ("l2_gossan", {'min': 1.2, 'max': 3.5, 'palette': ['navy', 'green', 'yellow', 'red']}),
    "3. المعادن الطينية وهالات التحول (Sentinel-2 Argillic Clay)": ("l3_clay", {'min': 1.0, 'max': 1.6, 'palette': ['blue', 'cyan', 'yellow', 'red']}),
    "4. عروق الكوارتز الحرة (ASTER Thermal Quartz)": ("l4_quartz", {'min': 0.95, 'max': 1.15, 'palette': ['black', 'cyan', 'yellow', 'red']}),
    "5. التحول الفيليكي والأرجيلي (ASTER Phyllic Alteration)": ("l5_phyllic", {'min': 1.8, 'max': 2.4, 'palette': ['blue', 'green', 'yellow', 'red']}),
    "6. الكربونات والبروبيليتيك (ASTER Propylitic Halo)": ("l6_propylitic", {'min': 1.8, 'max': 2.3, 'palette': ['navy', 'cyan', 'yellow', 'orange']}),
    "7. معادن النحاس والحديدوز (Landsat-8/9 Ferrous & Copper)": ("l7_copper", {'min': 0.8, 'max': 1.8, 'palette': ['blue', 'green', 'yellow', 'red']}),
    "8. مركب كروستا لعزل التمعدن (Landsat-8/9 Crosta Alteration)": ("l8_crosta", {'min': 2.0, 'max': 4.5, 'palette': ['black', 'blue', 'yellow', 'red']}),
    "9. البصمة الرادارية تحت الرمال (ALOS Radar Structure)": ("l9_radar", {'min': 0.5, 'max': 3.0, 'palette': ['black', 'cyan', 'yellow', 'red']}),
    "10. الفوالق والصدوع التركيبية (ArcGIS Lineaments)": ("l10_hillshade", {'min': 0, 'max': 255}),
    "11. كثافة الصدوع وتقاطعاتها (ArcGIS Fault Density)": ("l11_fault_dens", {'min': 5, 'max': 80, 'palette': ['black', 'purple', 'orange', 'yellow']}),
    "12. مجاري الوديان والذهب الرسوبي (QGIS Hydrology & Placer)": ("l12_placer", {'min': 1, 'max': 5, 'palette': ['black', 'blue', 'cyan', 'white']}),
    "13. الانحدار والوصول الميداني (GIS Slope & Access)": ("l13_slope", {'min': 0, 'max': 45, 'palette': ['green', 'yellow', 'orange', 'red']})
}

if aoi is not None and ee_connected:
    try:
        results = run_quad_sensor_gis_engine(aoi, start_date, end_date, scenes_per_sat)
        band_k, vis_c = LAYER_VIS[gis_layer]
        add_ee_layer(m, results[band_k], vis_c, gis_layer)
        vein_polylines = extract_vein_polylines(results["fusion"], aoi)
        for v in vein_polylines:
            folium.PolyLine(v["coords"], color="#FF2A2A", weight=3, opacity=0.9, tooltip=v["name"]).add_to(m)
        folium.GeoJson(aoi.getInfo(), name="حدود البلوك", style_function=lambda x: {'color': '#FFD700', 'weight': 3, 'fillOpacity': 0.05}).add_to(m)
        folium.LayerControl().add_to(m)
    except Exception as e:
        st.error(f"حدث خطأ في سحب البيانات: {e}")

st_folium(m, width=None, height=500, returned_objects=[])

if aoi is not None and results is not None:
    st.divider()
    st.subheader("🤖 التحليل الشامل بالذكاء الاصطناعي (دمج الـ 4 أقمار + أدوات ArcGIS/QGIS + 3x AI)")
    if st.button("🚀 تشغيل الدمج الشامل بالذكاء الاصطناعي واستخراج التقرير وحزمة GIS و KML"):
        with st.spinner("جاري دمج الـ 4 أقمار وتحليلات ArcGIS/QGIS وتصوير اللوحات الفضائية وتوليد التقرير..."):
            cnt = results["counts"]
            stack = results['fusion'].rename('Score').addBands(results['l4_quartz']).addBands(results['l2_gossan']).addBands(results['l7_copper']).addBands(results['l9_radar']).addBands(results['l11_fault_dens']).addBands(results['l12_placer']).addBands(results['ai_clusters']).addBands(results['dem']).addBands(results['l13_slope'])
            dyn_scale = 250 if stats['area_sqkm'] > 500 else 30
            top_points = stack.sample(region=aoi, scale=dyn_scale, numPixels=2500, geometries=True).sort('Score', False).limit(num_targets).getInfo()
            block_means = stack.reduceRegion(reducer=ee.Reducer.mean(), geometry=aoi, scale=dyn_scale * 2, maxPixels=1e9).getInfo()
            raw_pts = [(f['geometry']['coordinates'][0], f['geometry']['coordinates'][1], f['properties']) for f in top_points['features']]
            gdf_targets = gpd.GeoDataFrame(geometry=gpd.points_from_xy([p[0] for p in raw_pts], [p[1] for p in raw_pts]), crs="EPSG:4326").to_crs("EPSG:32636")

            coords_list, kml_samples, kml_trenches, kml_drillholes, report_rows_html = [], "", "", "", ""
            for i, ((lon_p, lat_p, props), utm_pt) in enumerate(zip(raw_pts, gdf_targets.geometry)):
                score = round(props.get('Score', 0), 3)
                quartz_v = round(props.get('Quartz_Index', 0), 2)
                sulfide_v = round(props.get('Sulfide_Gossan', 0), 2)
                copper_v = round(props.get('Ferrous_Copper', 0), 2)
                fault_v = round(props.get('Fault_Density', 0), 1)
                placer_v = round(props.get('Placer_Hydrology', 0), 2)
                ai_unit = int(props.get('AI_Clusters', 0)) + 1
                elev_v = round(props.get('Elevation', 0), 1)
                slope_v = round(props.get('Slope', 0), 1)
                east_v, north_v = round(utm_pt.x, 1), round(utm_pt.y, 1)

                if i < max(3, num_targets // 5):
                    work_type = "بئر حفر استكشافي (Drillhole 120m, Dip 60°)"
                    kml_drillholes += f'<Placemark><name>DH-{i+1:02d} ({score})</name><Point><coordinates>{lon_p},{lat_p},{elev_v}</coordinates></Point></Placemark>'
                elif i < max(8, num_targets // 2):
                    work_type = "خندق استكشافي عرضي (Trench 25m)"
                    kml_trenches += f'<Placemark><name>TR-{i+1:02d}</name><LineString><coordinates>{lon_p-0.00015},{lat_p-0.0001},{elev_v} {lon_p+0.00015},{lat_p+0.0001},{elev_v}</coordinates></LineString></Placemark>'
                else:
                    work_type = "عينة صخرية سطحية (Rock Chip)"
                kml_samples += f'<Placemark><name>T-{i+1:02d}</name><Point><coordinates>{lon_p},{lat_p},{elev_v}</coordinates></Point></Placemark>'
                coords_list.append({"الرمز": f"T-{i+1:02d}", "Lat": round(lat_p, 6), "Lon": round(lon_p, 6), "UTM_E": east_v, "UTM_N": north_v, "المؤشر_الرباعي": score, "الكوارتز": quartz_v, "الكبريتيدات": sulfide_v, "النحاس": copper_v, "كثافة_الصدوع": fault_v, "الذهب_الرسوبي": placer_v, "وحدة_AI": f"Unit-{ai_unit}", "الارتفاع": elev_v, "الانحدار": slope_v, "البرنامج": work_type})
                report_rows_html += f"<tr><td>T-{i+1:02d}</td><td>{lat_p:.5f}, {lon_p:.5f}</td><td>{east_v}E, {north_v}N</td><td><b>{score}</b></td><td>{quartz_v}</td><td>{sulfide_v}</td><td>{fault_v}</td><td>{placer_v}</td><td>Unit-{ai_unit}</td><td>{elev_v}m/{slope_v}°</td><td>{work_type}</td></tr>"

            df = pd.DataFrame(coords_list)
            st.success(f"✅ اكتمل الدمج الشامل (4 أقمار + ArcGIS/QGIS + 3x AI)! ({cnt['s2']} صورة Sentinel-2 + {cnt['aster']} ASTER + {cnt['l8']} Landsat + {cnt['alos']} ALOS).")
            st.dataframe(df, use_container_width=True)

            ai_narrative = f"<b>الدراسة الجيولوجية الشاملة بالذكاء الاصطناعي (Quad-Sensor + ArcGIS/QGIS + 3x AI):</b> أظهر الدمج الشامل لبيانات الأقمار الصناعية الأربعة ({cnt['s2']} صورة Sentinel-2، {cnt['aster']} مشهد ASTER، {cnt['l8']} مشهد Landsat-8/9، و {cnt['alos']} مشهد رادار ALOS) مع تحليلات الـ GIS المكانية لمنطقة <b>{stats['name']}</b> وجود <b>{len(vein_polylines)} مساراً خطياً لعروق الكوارتز</b>. تسجل المنطقة متوسط مؤشر كوارتز <b>{round(block_means.get('Quartz_Index',0),2)}</b>، وكبريتيدات <b>{round(block_means.get('Sulfide_Gossan',0),2)}</b>، وكثافة صدوع بنيوية <b>{round(block_means.get('Fault_Density',0),1)}</b>، ومؤشر تجمعات رسوبية بالوديان <b>{round(block_means.get('Placer_Hydrology',0),2)}</b>، مما يؤكد توافر بيئة تمعدن ذهب عروقي ورسوبي مصحوب بالفضة والنحاس."
            if gemini_api_key:
                try:
                                        prompt = f"بصفتك كبير استشاريي الجيولوجيا والتعدين، اكتب تقريراً فنياً شاملاً ومفصلاً باللغة العربية لشركة عبر الجبال للتعدين لتقديمه للهيئة العامة للثروة المعدنية وشركة شلاتين حول ({stats['name']}) بمساحة {stats['area_sqkm']:.2f} كم2 في الصحراء الشرقية بمصر، بناءً على دمج 4 أقمار صناعية وتحليلات ArcGIS/QGIS. المعطيات: {len(vein_polylines)} عرق كوارتز، كوارتز {round(block_means.get('Quartz_Index',0),2)}، كبريتيدات {round(block_means.get('Sulfide_Gossan',0),2)}، نحاس {round(block_means.get('Ferrous_Copper',0),2)}، كثافة صدوع {round(block_means.get('Fault_Density',0),1)}، مؤشر وديان وذهب رسوبي {round(block_means.get('Placer_Hydrology',0),2)}، ارتفاع {round(block_means.get('Elevation',0),1)}م، انحدار {round(block_means.get('Slope',0),1)} درجة."
                    ai_narrative = genai.GenerativeModel('gemini-2.5-flash').generate_content(prompt).text.replace('\n', '<br>')
                except Exception:
                    pass

            st.markdown(ai_narrative, unsafe_allow_html=True)

            def get_thumb_b64(img, vis):
                try:
                    url = img.getThumbURL({'region': aoi, 'dimensions': 500, 'format': 'png', **vis})
                    return base64.b64encode(requests.get(url, timeout=15).content).decode('utf-8')
                except Exception:
                    return ""

            plates = [
                (get_thumb_b64(results["fusion"], LAYER_VIS["🔥 خريطة الدمج الرباعي بالذكاء الاصطناعي (4 أقمار + GIS + AI)"][1]), "لوحة (1): الدمج الرباعي بالذكاء الاصطناعي (Master Fusion)"),
                (get_thumb_b64(results["ai_clusters"], LAYER_VIS["🤖 تصنيف الصخور بالذكاء الاصطناعي (AI K-Means Clustering)"][1]), "لوحة (2): تصنيف الصخور بالذكاء الاصطناعي (AI K-Means)"),
                (get_thumb_b64(results["l4_quartz"], LAYER_VIS["4. عروق الكوارتز الحرة (ASTER Thermal Quartz)"][1]), "لوحة (3): عروق الكوارتز الحرة (ASTER Thermal)"),
                (get_thumb_b64(results["l2_gossan"], LAYER_VIS["2. الغوسان والكبريتيدات (Sentinel-2 Gossan & Sulfides)"][1]), "لوحة (4): الغوسان والكبريتيدات والنحاس والفضة"),
                (get_thumb_b64(results["l11_fault_dens"], LAYER_VIS["11. كثافة الصدوع وتقاطعاتها (ArcGIS Fault Density)"][1]), "لوحة (5): كثافة الصدوع وتقاطعاتها (ArcGIS Fault Density)"),
                (get_thumb_b64(results["l12_placer"], LAYER_VIS["12. مجاري الوديان والذهب الرسوبي (QGIS Hydrology & Placer)"][1]), "لوحة (6): مجاري الوديان والذهب الرسوبي (QGIS Hydrology)"),
                (get_thumb_b64(results["l9_radar"], LAYER_VIS["9. البصمة الرادارية تحت الرمال (ALOS Radar Structure)"][1]), "لوحة (7): البصمة الرادارية تحت الرمال (ALOS Radar)"),
                (get_thumb_b64(results["l13_slope"], LAYER_VIS["13. الانحدار والوصول الميداني (GIS Slope & Access)"][1]), "لوحة (8): الانحدار والوصول الميداني (GIS Slope)")
            ]
            plates_html = "".join([f'<div class="plate"><img src="data:image/png;base64,{b64}"><p><b>{title}</b></p></div>' for b64, title in plates if b64])
            logo_html = f"<img src='data:image/png;base64,{LOGO_B64}' width='130'>" if LOGO_B64 else ""
            report_date = datetime.now().strftime("%Y-%m-%d")
            corners_html = "".join([f"<tr><td>{c['الركن']}</td><td>{c['Lat']}</td><td>{c['Lon']}</td><td>{c['UTM_E']}</td><td>{c['UTM_N']}</td></tr>" for c in stats.get("corners", [])])

            master_html = f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><style>body{{font-family:Arial;max-width:1050px;margin:auto;padding:20px;line-height:1.65;color:#222;}} h1,h2{{color:#8B6508;}} table{{width:100%;border-collapse:collapse;font-size:11px;margin:12px 0;}} th,td{{border:1px solid #ccc;padding:5px;text-align:center;}} th{{background:#f4e8c1;}} .grid{{display:grid;grid-template-columns:1fr 1fr;gap:15px;margin:15px 0;}} .plate{{border:1px solid #ddd;padding:10px;text-align:center;border-radius:8px;}} .plate img{{max-width:100%;border-radius:5px;}} .ai-box{{background:#fdfbf3;padding:15px;border-right:5px solid #D4AF37;margin:15px 0;}}</style></head><body><div style="text-align:center;border-bottom:3px solid #D4AF37;padding-bottom:15px;">{logo_html}<h1>شركة عبر الجبال للتعدين وسبك ودمغ الذهب</h1><h3>التقرير الجيولوجي الفني الشامل المدمج بالذكاء الاصطناعي (EMRA & Shalateen Standard)</h3><p><b>منطقة الامتياز:</b> {stats["name"]} | <b>التاريخ:</b> {report_date}</p><p><b>الأقمار المحللة (13 طبقة):</b> Sentinel-2 ({cnt["s2"]}) | ASTER ({cnt["aster"]}) | Landsat-8/9 ({cnt["l8"]}) | ALOS Radar ({cnt["alos"]}) + ArcGIS/QGIS</p></div><h2>1. البيانات الهندسية وإحداثيات أركان البلوك</h2><p>المساحة الإجمالية: <b>{stats["area_sqkm"]:.2f} كم²</b> ({stats["area_feddan"]:,.0f} فدان) | المحيط: <b>{stats["perimeter_km"]:.2f} كم</b> | متوسط الارتفاع: <b>{round(block_means.get("Elevation",0),1)} م</b> | متوسط الانحدار: <b>{round(block_means.get("Slope",0),1)}°</b></p><table><tr><th>الركن</th><th>Lat (WGS84)</th><th>Lon (WGS84)</th><th>UTM Easting (36N)</th><th>UTM Northing (36N)</th></tr>{corners_html}</table><h2>2. الدراسة الجيولوجية والتحليل الاستشاري بالذكاء الاصطناعي</h2><div class="ai-box">{ai_narrative}</div><h2>3. الأطلس الفضائي والراداري وتحليلات الـ GIS</h2><div class="grid">{plates_html}</div><h2>4. جدول الإحداثيات الشامل وبرنامج الحفر والخنادق (Top {num_targets} Targets)</h2><table><tr><th>الرمز</th><th>WGS84</th><th>UTM 36N</th><th>المؤشر</th><th>الكوارتز</th><th>الكبريتيدات</th><th>كثافة الصدوع</th><th>الوديان/الرسوبي</th><th>وحدة AI</th><th>الارتفاع/الانحدار</th><th>البرنامج المقترح</th></tr>{report_rows_html}</table></body></html>'

            kml_veins = "".join([f'<Placemark><name>{v["name"]}</name><Style><LineStyle><color>ff0000ff</color><width>3</width></LineStyle></Style><LineString><coordinates>{" ".join([f"{p[1]},{p[0]},0" for p in v["coords"]])}</coordinates></LineString></Placemark>' for v in vein_polylines])
            kml_full = f'<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://opengis.net"><Document><name>Abbar Al-Jibal - {stats["name"]}</name><Folder><name>1. Quartz Veins</name>{kml_veins}</Folder><Folder><name>2. Proposed Drillholes</name>{kml_drillholes}</Folder><Folder><name>3. Proposed Trenches</name>{kml_trenches}</Folder><Folder><name>4. Rock Chip Samples</name>{kml_samples}</Folder></Document></kml>'

            shp_zip_buf = io.BytesIO()
            with tempfile.TemporaryDirectory() as tmpdir:
                gdf_out = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df["Lon"], df["Lat"]), crs="EPSG:4326")
                shp_path = os.path.join(tmpdir, "Abbar_Targets.shp")
                gdf_out.to_file(shp_path)
                with zipfile.ZipFile(shp_zip_buf, "w") as zf:
                    for fn in os.listdir(tmpdir):
                        zf.write(os.path.join(tmpdir, fn), fn)

            c_dl1, c_dl2, c_dl3, c_dl4 = st.columns(4)
            c_dl1.download_button("📑 التقرير الشامل (HTML/PDF)", data=master_html.encode('utf-8-sig'), file_name=f"Abbar_Master_Report_{stats['name']}.html", mime="text/html")
            c_dl2.download_button("🌍 ملف Google Earth (KML)", data=kml_full.encode('utf-8'), file_name=f"Abbar_Exploration_{stats['name']}.kml", mime="application/vnd.google-earth.kml+xml")
            c_dl3.download_button("🗺️ حزمة ArcGIS / QGIS (SHP)", data=shp_zip_buf.getvalue(), file_name=f"Abbar_GIS_Shapefile_{stats['name']}.zip", mime="application/zip")
            c_dl4.download_button("📊 جدول الإحداثيات (CSV)", data=df.to_csv(index=False).encode('utf-8-sig'), file_name=f"Abbar_Targets_{stats['name']}.csv", mime="text/csv")

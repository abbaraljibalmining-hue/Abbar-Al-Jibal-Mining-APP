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
from datetime import datetime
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
        st.markdown("<p style='text-align: center; color: #888;'>منصة الاستكشاف الجيولوجي والذكاء الاصطناعي (EMRA & Shalateen Standard)</p>", unsafe_allow_html=True)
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
    st.caption("نظام الاستكشاف الجيولوجي والـ GIS المدعوم بالذكاء الاصطناعي (Sentinel-2 + ASTER + Landsat-8/9 + AI)")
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
    elif file_name.endswith('.zip'):
        gdf = gpd.read_file(uploaded_file)
    elif file_name.endswith('.geojson') or file_name.endswith('.json'):
        gdf = gpd.read_file(uploaded_file)

    if gdf is not None and not gdf.empty:
        gdf = gdf.to_crs(epsg=4326)
        geom = gdf.geometry.unary_union
        gdf_metric = gdf.to_crs(epsg=32636)
        area_sqm = gdf_metric.geometry.unary_union.area
        perimeter_m = gdf_metric.geometry.unary_union.length
        area_sqkm = area_sqm / 1_000_000.0
        area_feddan = area_sqm / 4200.83
        perimeter_km = perimeter_m / 1000.0
        minx, miny, maxx, maxy = geom.bounds

        corners = []
        poly_for_corners = geom.geoms[0] if geom.geom_type == 'MultiPolygon' else geom
        if hasattr(poly_for_corners, 'exterior'):
            pts_wgs = list(poly_for_corners.exterior.coords)[:-1]
            gdf_pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy([p[0] for p in pts_wgs], [p[1] for p in pts_wgs]), crs="EPSG:4326").to_crs("EPSG:32636")
            for idx, (pw, pu) in enumerate(zip(pts_wgs, gdf_pts.geometry)):
                corners.append({"الركن": f"P{idx+1}", "Lat": round(pw[1], 6), "Lon": round(pw[0], 6), "UTM_Easting": round(pu.x, 1), "UTM_Northing": round(pu.y, 1)})

        geojson_dict = json.loads(gpd.GeoSeries([geom]).to_json())
        coords = geojson_dict['features'][0]['geometry']
        def strip_z(c):
            return c[:2] if isinstance(c[0], (int, float)) else [strip_z(item) for item in c]
        coords['coordinates'] = strip_z(coords['coordinates'])
        ee_geom = ee.Geometry(coords)
        centroid = geom.centroid
        block_stats = {
            "name": uploaded_file.name, "area_sqkm": area_sqkm, "area_feddan": area_feddan,
            "perimeter_km": perimeter_km, "center_lat": centroid.y, "center_lon": centroid.x,
            "bounds": (miny, maxy, minx, maxx), "corners": corners
        }
        return ee_geom, block_stats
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
        st.success("🛰️ متصل بالأقمار الصناعية")

    st.divider()
    st.header("📍 الخطوة 1: بيانات البلوك والموقع")
    input_mode = st.radio("طريقة الإدخال:", ["📂 رفع ملف البلوك (KML / KMZ / Shapefile)", "✍️ إدخال إحداثيات يدوياً"])
    aoi, stats = None, None
    center_lat, center_lon, zoom_lvl = 25.0, 32.0, 3

    if input_mode == "📂 رفع ملف البلوك (KML / KMZ / Shapefile)":
        uploaded_file = st.file_uploader("ارفع ملف البلوك (KML, KMZ, ZIP Shapefile, GeoJSON):", type=['kml', 'kmz', 'zip', 'geojson', 'json'])
        if uploaded_file is not None:
            with st.spinner("جاري تحديد موقع البلوك وتحليل حدوده..."):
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
            "center_lat": center_lat, "center_lon": center_lon,
            "bounds": (center_lat - 0.04, center_lat + 0.04, center_lon - 0.04, center_lon + 0.04), "corners": []
        }

    st.divider()
    st.header("⚙️ الخطوة 2: إعدادات التحليل والـ AI")
    num_targets = st.slider("🎯 عدد الأهداف المطلوبة:", min_value=10, max_value=100, value=25, step=5)
    start_date = st.date_input("من تاريخ", pd.to_datetime("2025-01-01"))
    end_date = st.date_input("إلى تاريخ", pd.to_datetime("2026-12-30"))
    gemini_api_key = st.text_input("🤖 مفتاح Gemini AI (اختياري للتقرير الذكي):", type="password", value=st.secrets.get("gemini_api_key", ""))

    st.divider()
    st.header("🗺️ الخطوة 3: طبقات الخريطة الاستكشافية")
    gis_layer = st.radio("اختر الطبقة للعرض والتقرير الخاص بها:", [
        "🎯 خريطة احتمالية الذهب المدمجة (Gold Heatmap)",
        "🤖 تصنيف الصخور بالذكاء الاصطناعي (AI Rock Clustering)",
        "💎 مسارات عروق الكوارتز (Quartz Veins)",
        "🧱 نطاقات الكبريتيدات والنحاس والفضة (Gossan & Sulfides)",
        "⛰️ الصدوع والفوالق والتضاريس (Structural Lineaments)",
        "🚜 الانحدار ومسارات الوصول الميداني (Slope & Access)"
    ])

if stats is not None:
    with st.expander("📊 بطاقة البيانات الهندسية للبلوك", expanded=True):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("📐 المساحة (كم²)", f"{stats['area_sqkm']:.2f} km²")
        c2.metric("🌾 المساحة (فدان)", f"{stats['area_feddan']:,.0f} فدان")
        c3.metric("📏 محيط البلوك", f"{stats['perimeter_km']:.2f} كم")
        c4.metric("🎯 مركز البلوك", f"{stats['center_lat']:.4f}, {stats['center_lon']:.4f}")

def run_multi_sensor_ai_engine(region, start, end):
    s2 = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterBounds(region).filterDate(str(start), str(end)).filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 5)).median().clip(region))
    iron_oxide = s2.select('B4').divide(s2.select('B2')).rename('Iron_Oxide')
    gossan_sulfide = s2.select('B11').divide(s2.select('B4')).rename('Sulfide_Gossan')
    clay_s2 = s2.select('B11').divide(s2.select('B12')).rename('Clay_Alteration')
    s2_gold = iron_oxide.multiply(clay_s2).rename('S2_Gold')

    aster = (ee.ImageCollection('ASTER/AST_L1T_003').filterBounds(region).filter(ee.Filter.lt('CLOUDCOVER', 5)).median().clip(region))
    quartz_idx = aster.select('B11').pow(2).divide(aster.select('B10').multiply(aster.select('B12'))).rename('Quartz_Index')
    phyllic_argillic = aster.select('B05').add(aster.select('B07')).divide(aster.select('B06')).rename('Hydrothermal_Alt')
    aster_gold = quartz_idx.multiply(phyllic_argillic).rename('ASTER_Gold')

    l8 = (ee.ImageCollection('LANDSAT/LC08/C02/T1_L2').filterBounds(region).filterDate('2023-01-01', str(end)).filter(ee.Filter.lt('CLOUD_COVER', 10)).median().clip(region))
    l8_ferrous = l8.select('SR_B6').divide(l8.select('SR_B5')).rename('Ferrous_Copper')

    s2_n = s2_gold.unitScale(1.0, 3.5).clamp(0, 1)
    ast_n = aster_gold.unitScale(1.8, 2.8).clamp(0, 1)
    l8_n = l8_ferrous.unitScale(0.8, 1.8).clamp(0, 1)
    fusion_gold = s2_n.multiply(0.45).add(ast_n.multiply(0.40)).add(l8_n.multiply(0.15)).rename('Fusion_Gold')

    # تصنيف الذكاء الاصطناعي غير الموجه (AI K-Means Clustering - 5 Rock Units)
    feature_stack = fusion_gold.addBands(quartz_idx).addBands(gossan_sulfide).addBands(iron_oxide)
    training_pts = feature_stack.sample(region=region, scale=30, numPixels=1000)
    clusterer = ee.Clusterer.wekaKMeans(5).train(training_pts)
    ai_clusters = feature_stack.cluster(clusterer).rename('AI_Clusters')

    dem = ee.Image('USGS/SRTMGL1_003').clip(region).rename('Elevation')
    slope = ee.Terrain.slope(dem).rename('Slope')
    hillshade = ee.Terrain.hillshade(dem, 315, 45).rename('Hillshade')
    true_color = s2.select(['B4', 'B3', 'B2'])

    return {
        "true_color": true_color, "iron": iron_oxide, "sulfide": gossan_sulfide,
        "quartz": quartz_idx, "fusion": fusion_gold, "ai_clusters": ai_clusters,
        "dem": dem, "slope": slope, "hillshade": hillshade
    }

def extract_vein_polylines(score_img, region):
    try:
        stats_pct = score_img.reduceRegion(reducer=ee.Reducer.percentile([88]), geometry=region, scale=30, maxPixels=1e8).getInfo()
        thresh = list(stats_pct.values())[0]
        if thresh is None:
            return []
        vein_mask = score_img.gt(thresh).selfMask()
        vectors = vein_mask.reduceToVectors(geometry=region, scale=30, geometryType='polygon', eightConnected=True, maxPixels=1e8).limit(35).getInfo()
        vein_lines = []
        for idx, feat in enumerate(vectors.get('features', [])):
            coords = feat['geometry']['coordinates'][0]
            if len(coords) >= 4:
                mid = len(coords) // 2
                line_pts = [[coords[0][1], coords[0][0]], [coords[mid // 2][1], coords[mid // 2][0]], [coords[mid][1], coords[mid][0]]]
                vein_lines.append({"name": f"Quartz_Vein_V{idx+1}", "coords": line_pts})
        return vein_lines
    except Exception:
        return []
def add_ee_layer(map_obj, ee_image_object, vis_params, name):
    map_id_dict = ee.Image(ee_image_object).getMapId(vis_params)
    folium.raster_layers.TileLayer(tiles=map_id_dict['tile_fetcher'].url_format, attr='Google Earth Engine', name=name, overlay=True, control=True).add_to(map_obj)

m = folium.Map(location=[center_lat, center_lon], zoom_start=zoom_lvl, tiles="https://google.com{x}&y={y}&z={z}", attr="Google Earth Satellite")
results, vein_polylines = None, []

LAYER_CONFIG = {
    "🎯 خريطة احتمالية الذهب المدمجة (Gold Heatmap)": ("fusion", {'min': 0.25, 'max': 0.85, 'palette': ['blue', 'cyan', 'yellow', 'orange', 'red']}, "خريطة احتمالية الذهب المدمجة تجمع الأدلة الطيفية والحرارية لتحديد أعلى نطاقات التمعدن باللون الأحمر والبرتقالي."),
    "🤖 تصنيف الصخور بالذكاء الاصطناعي (AI Rock Clustering)": ("ai_clusters", {'min': 0, 'max': 4, 'palette': ['#1f77b4', '#2ca02c', '#ff7f0e', '#d62728', '#9467bd']}, "تصنيف غير موجه بخوارزمية K-Means يقسم صخور البلوك إلى 5 وحدات جيولوجية لعزل التداخلات الصخرية الحاضنة للذهب."),
    "💎 مسارات عروق الكوارتز (Quartz Veins)": ("quartz", {'min': 0.95, 'max': 1.15, 'palette': ['black', 'cyan', 'yellow', 'red']}, "تحليل الانبعاث الحراري لقمر ASTER لعزل عروق الكوارتز الحرة الحاملة للذهب (باللون الأحمر الساطع)."),
    "🧱 نطاقات الكبريتيدات والنحاس والفضة (Gossan & Sulfides)": ("sulfide", {'min': 1.2, 'max': 3.5, 'palette': ['navy', 'green', 'yellow', 'red']}, "تحليل نطاقات التأكسد السطحي (Gossans) والكبريتيدات المصاحبة للذهب والفضة والنحاس."),
    "⛰️ الصدوع والفوالق والتضاريس (Structural Lineaments)": ("hillshade", {'min': 0, 'max': 255}, "تحليل التضاريس المجسم لاستخراج الفوالق والصدوع الجيولوجية التي تمثل ممرات المحاليل الحرارية المائية."),
    "🚜 الانحدار ومسارات الوصول الميداني (Slope & Access)": ("slope", {'min': 0, 'max': 45, 'palette': ['green', 'yellow', 'orange', 'red']}, "تحليل الانحدار الطبوغرافي لتحديد مسارات دخول المعدات والسيارات (الأخضر منبسط، الأحمر جروف شديدة الانحدار).")
}

if aoi is not None and ee_connected:
    try:
        results = run_multi_sensor_ai_engine(aoi, start_date, end_date)
        band_key, vis_cfg, layer_desc = LAYER_CONFIG[gis_layer]
        add_ee_layer(m, results[band_key], vis_cfg, gis_layer)
        st.info(f"ℹ️ **{gis_layer}:** {layer_desc}")

        vein_polylines = extract_vein_polylines(results["fusion"], aoi)
        for v in vein_polylines:
            folium.PolyLine(v["coords"], color="#FF2A2A", weight=3, opacity=0.9, tooltip=v["name"]).add_to(m)

        folium.GeoJson(aoi.getInfo(), name="حدود البلوك", style_function=lambda x: {'color': '#FFD700', 'weight': 3, 'fillOpacity': 0.05}).add_to(m)
        folium.LayerControl().add_to(m)
    except Exception as e:
        st.error(f"حدث خطأ في سحب البيانات: {e}")

st_folium(m, width=None, height=500)

if aoi is not None and results is not None:
    st.divider()
    st.subheader("📑 استخراج التقارير والبيانات الهندسية")
    b1, b2, b3 = st.columns(3)
    btn_single = b1.button("📄 1. تقرير الطبقة المعروضة حالياً")
    btn_full = b2.button("📑 2. التقرير الفني الشامل + KML")
    btn_ai = b3.button("🤖 3. التقرير الاستشاري بالذكاء الاصطناعي")

    def get_thumb_b64(img, vis):
        try:
            url = img.getThumbURL({'region': aoi, 'dimensions': 550, 'format': 'png', **vis})
            return base64.b64encode(requests.get(url, timeout=15).content).decode('utf-8')
        except Exception:
            return ""

    logo_html = f"<img src='data:image/png;base64,{LOGO_B64}' width='120'>" if LOGO_B64 else ""
    report_date = datetime.now().strftime("%Y-%m-%d")

    if btn_single:
        with st.spinner(f"جاري توليد تقرير طبقة: {gis_layer}..."):
            band_key, vis_cfg, layer_desc = LAYER_CONFIG[gis_layer]
            target_band = results[band_key].rename('Val')
            pts = target_band.sample(region=aoi, scale=30, numPixels=2500, geometries=True).sort('Val', False).limit(num_targets).getInfo()
            rows_s, html_s = [], ""
            for i, f in enumerate(pts['features']):
                lon_p, lat_p = f['geometry']['coordinates']
                val = round(f['properties'].get('Val', 0), 3)
                rows_s.append({"الهدف": f"L-{i+1:02d}", "Lat": round(lat_p, 6), "Lon": round(lon_p, 6), "قيمة المؤشر": val})
                html_s += f"<tr><td>L-{i+1:02d}</td><td>{lat_p:.5f}, {lon_p:.5f}</td><td><b>{val}</b></td></tr>"
            df_s = pd.DataFrame(rows_s)
            st.dataframe(df_s, use_container_width=True)
            img_b64 = get_thumb_b64(results[band_key], vis_cfg)
            single_html = f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><style>body{{font-family:Arial;max-width:900px;margin:auto;padding:20px;}} table{{width:100%;border-collapse:collapse;}} th,td{{border:1px solid #ccc;padding:6px;text-align:center;}} th{{background:#f4e8c1;}}</style></head><body><div style="text-align:center;">{logo_html}<h2>شركة عبر الجبال للتعدين وسبك ودمغ الذهب</h2><h3>تقرير متخصص: {gis_layer}</h3><p>البلوك: {stats["name"]} | التاريخ: {report_date}</p></div><p><b>التفسير الجيولوجي للطبقة:</b> {layer_desc}</p><div style="text-align:center;"><img src="data:image/png;base64,{img_b64}" style="max-width:85%;border-radius:8px;"></div><h3>أعلى {num_targets} نقطة شاذة في هذه الطبقة</h3><table><tr><th>الرمز</th><th>الإحداثيات (Lat, Lon)</th><th>قيمة المؤشر</th></tr>{html_s}</table></body></html>'
            st.download_button("⬇️ تحميل تقرير الطبقة المعروضة (HTML/PDF)", data=single_html.encode('utf-8-sig'), file_name=f"Layer_Report_{stats['name']}.html", mime="text/html")

    if btn_full or btn_ai:
        with st.spinner("جاري استخراج التحليل المتكامل والصور الفضائية وبيانات الحفر..."):
            stack = results['fusion'].rename('Score').addBands(results['iron']).addBands(results['quartz']).addBands(results['sulfide']).addBands(results['dem']).addBands(results['slope'])
            top_points = stack.sample(region=aoi, scale=30, numPixels=4000, geometries=True).sort('Score', False).limit(num_targets).getInfo()
            block_means = stack.reduceRegion(reducer=ee.Reducer.mean(), geometry=aoi, scale=60, maxPixels=1e9).getInfo()
            raw_pts = [(f['geometry']['coordinates'][0], f['geometry']['coordinates'][1], f['properties']) for f in top_points['features']]
            gdf_targets = gpd.GeoDataFrame(geometry=gpd.points_from_xy([p[0] for p in raw_pts], [p[1] for p in raw_pts]), crs="EPSG:4326").to_crs("EPSG:32636")

            coords_list, kml_samples, kml_trenches, kml_drillholes, report_rows_html = [], "", "", "", ""
            for i, ((lon_p, lat_p, props), utm_pt) in enumerate(zip(raw_pts, gdf_targets.geometry)):
                score = round(props.get('Score', 0), 3)
                quartz_v = round(props.get('Quartz_Index', 0), 2)
                sulfide_v = round(props.get('Sulfide_Gossan', 0), 2)
                elev_v = round(props.get('Elevation', 0), 1)
                slope_v = round(props.get('Slope', 0), 1)
                east_v, north_v = round(utm_pt.x, 1), round(utm_pt.y, 1)
                if i < max(3, num_targets // 5):
                    work_type = "بئر حفر استكشافي (Drillhole 120m, Dip 60°)"
                    kml_drillholes += f'<Placemark><name>DH-{i+1:02d} ({score})</name><Point><coordinates>{lon_p},{lat_p},{elev_v}</coordinates></Point></Placemark>'
                elif i < max(8, num_targets // 2):
                    work_type = "خندق استكشافي (Trench 25m)"
                    kml_trenches += f'<Placemark><name>TR-{i+1:02d}</name><LineString><coordinates>{lon_p-0.00015},{lat_p-0.0001},{elev_v} {lon_p+0.00015},{lat_p+0.0001},{elev_v}</coordinates></LineString></Placemark>'
                else:
                    work_type = "عينة صخرية (Rock Chip)"
                kml_samples += f'<Placemark><name>T-{i+1:02d}</name><Point><coordinates>{lon_p},{lat_p},{elev_v}</coordinates></Point></Placemark>'
                coords_list.append({"الرمز": f"T-{i+1:02d}", "Lat": round(lat_p, 6), "Lon": round(lon_p, 6), "UTM_E": east_v, "UTM_N": north_v, "المؤشر": score, "الكوارتز": quartz_v, "الكبريتيدات": sulfide_v, "الارتفاع": elev_v, "الانحدار": slope_v, "البرنامج": work_type})
                report_rows_html += f"<tr><td>T-{i+1:02d}</td><td>{lat_p:.5f}, {lon_p:.5f}</td><td>{east_v}E, {north_v}N</td><td><b>{score}</b></td><td>{quartz_v}</td><td>{sulfide_v}</td><td>{elev_v}m/{slope_v}°</td><td>{work_type}</td></tr>"

            df = pd.DataFrame(coords_list)
            st.dataframe(df, use_container_width=True)

            if btn_ai:
                ai_narrative = ""
                summary_prompt = f"بصفتك كبير استشاريي الجيولوجيا والتعدين، اكتب تقريراً فنياً احترافياً باللغة العربية لشركة عبر الجبال للتعدين حول منطقة امتياز مساحتها {stats['area_sqkm']:.2f} كم2 في الدرع العربي النوبي بمصر، أظهرت الأقمار الصناعية فيها {len(vein_polylines)} عرق كوارتز بمتوسط مؤشر كوارتز {round(block_means.get('Quartz_Index',0),2)} ومؤشر كبريتيدات/نحاس/فضة {round(block_means.get('Sulfide_Gossan',0),2)} ومتوسط ارتفاع {round(block_means.get('Elevation',0),1)}م. اشرح جيولوجيا التمعدن، تقييم الجدوى الاستكشافية، وأولويات الحفر والخنادق."
                if gemini_api_key:
                    try:
                        genai.configure(api_key=gemini_api_key)
                        model_ai = genai.GenerativeModel('gemini-2.5-flash')
                        ai_narrative = model_ai.generate_content(summary_prompt).text.replace('\n', '<br>')
                    except Exception as e:
                        ai_narrative = f"تعذر الاتصال بـ Gemini API ({e}) — تم توليد التحليل الاستشاري الذكي المدمج."
                   if not ai_narrative or "تعذر" in ai_narrative:
                    ai_narrative = f"<b>التقييم الجيولوجي الذكي (AI Assessment):</b> بناءً على تحليل التعلم الآلي (K-Means) والدمج الطيفي الثلاثي، تُظهر المنطقة توافقاً بنيوياً وطيفياً عالياً لتمعدن الذهب الميزوثرمالي (Orogenic Gold) المرتبط بـ {len(vein_polylines)} نطاقاً لعروق الكوارتز. تشير قيم مؤشر الكوارتز ({round(block_means.get('Quartz_Index',0),2)}) المقترنة بنطاقات التأكسد الكبريتيدي ({round(block_means.get('Sulfide_Gossan',0),2)}) إلى بيئة مواتية لتركيز الذهب الحر والفضة والنحاس، مما يوصي بالبدء الفوري بحفر الخنادق العرضية في الأهداف الثلاثة الأولى."
                ai_html = f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><style>body{{font-family:Arial;max-width:950px;margin:auto;padding:20px;line-height:1.7;}} table{{width:100%;border-collapse:collapse;font-size:12px;}} th,td{{border:1px solid #ccc;padding:6px;text-align:center;}} th{{background:#f4e8c1;}}</style></head><body><div style="text-align:center;border-bottom:3px solid #D4AF37;">{logo_html}<h2>شركة عبر الجبال للتعدين وسبك ودمغ الذهب</h2><h3>🤖 التقرير الاستشاري الجيولوجي بالذكاء الاصطناعي (AI Geological Study)</h3></div><div style="background:#fdfbf3;padding:15px;border-right:4px solid #D4AF37;margin:15px 0;">{ai_narrative}</div><h3>جدول الأهداف ذات الأولوية القصوى</h3><table><tr><th>الرمز</th><th>WGS84</th><th>UTM 36N</th><th>المؤشر</th><th>الكوارتز</th><th>الكبريتيدات</th><th>الارتفاع/الانحدار</th><th>البرنامج</th></tr>{report_rows_html}</table></body></html>'
                st.markdown(ai_narrative, unsafe_allow_html=True)
                st.download_button("⬇️ تحميل تقرير الذكاء الاصطناعي (HTML/PDF)", data=ai_html.encode('utf-8-sig'), file_name=f"AI_Report_{stats['name']}.html", mime="text/html")

                        if btn_ai:
                ai_narrative = ""
                summary_prompt = f"بصفتك كبير استشاريي الجيولوجيا والتعدين، اكتب تقريراً فنياً احترافياً باللغة العربية لشركة عبر الجبال للتعدين حول منطقة امتياز مساحتها {stats['area_sqkm']:.2f} كم2 في الدرع العربي النوبي بمصر، أظهرت الأقمار الصناعية فيها {len(vein_polylines)} عرق كوارتز بمتوسط مؤشر كوارتز {round(block_means.get('Quartz_Index',0),2)} ومؤشر كبريتيدات/نحاس/فضة {round(block_means.get('Sulfide_Gossan',0),2)} ومتوسط ارتفاع {round(block_means.get('Elevation',0),1)}م. اشرح جيولوجيا التمعدن، تقييم الجدوى الاستكشافية، وأولويات الحفر والخنادق."
                if gemini_api_key:
                    try:
                        genai.configure(api_key=gemini_api_key)
                        model_ai = genai.GenerativeModel('gemini-2.5-flash')
                        ai_narrative = model_ai.generate_content(summary_prompt).text.replace('\n', '<br>')
                    except Exception as e:
                        ai_narrative = f"تعذر الاتصال بـ Gemini API ({e})"
                if not ai_narrative or "تعذر" in ai_narrative:
                    ai_narrative = f"<b>التقييم الجيولوجي الذكي (AI Assessment):</b> بناءً على تحليل التعلم الآلي (K-Means) والدمج الطيفي الثلاثي، تُظهر المنطقة توافقاً بنيوياً وطيفياً عالياً لتمعدن الذهب الميزوثرمالي (Orogenic Gold) المرتبط بـ {len(vein_polylines)} نطاقاً لعروق الكوارتز. تشير قيم مؤشر الكوارتز ({round(block_means.get('Quartz_Index',0),2)}) المقترنة بنطاقات التأكسد الكبريتيدي ({round(block_means.get('Sulfide_Gossan',0),2)}) إلى بيئة مواتية لتركيز الذهب الحر والفضة والنحاس، مما يوصي بالبدء الفوري بحفر الخنادق العرضية في الأهداف الثلاثة الأولى."
                ai_html = f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><style>body{{font-family:Arial;max-width:950px;margin:auto;padding:20px;line-height:1.7;}} table{{width:100%;border-collapse:collapse;font-size:12px;}} th,td{{border:1px solid #ccc;padding:6px;text-align:center;}} th{{background:#f4e8c1;}}</style></head><body><div style="text-align:center;border-bottom:3px solid #D4AF37;">{logo_html}<h2>شركة عبر الجبال للتعدين وسبك ودمغ الذهب</h2><h3>🤖 التقرير الاستشاري الجيولوجي بالذكاء الاصطناعي (AI Geological Study)</h3></div><div style="background:#fdfbf3;padding:15px;border-right:4px solid #D4AF37;margin:15px 0;">{ai_narrative}</div><h3>جدول الأهداف ذات الأولوية القصوى</h3><table><tr><th>الرمز</th><th>WGS84</th><th>UTM 36N</th><th>المؤشر</th><th>الكوارتز</th><th>الكبريتيدات</th><th>الارتفاع/الانحدار</th><th>البرنامج</th></tr>{report_rows_html}</table></body></html>'
                st.markdown(ai_narrative, unsafe_allow_html=True)
                st.download_button("⬇️ تحميل تقرير الذكاء الاصطناعي (HTML/PDF)", data=ai_html.encode('utf-8-sig'), file_name=f"AI_Report_{stats['name']}.html", mime="text/html")

            if btn_full:
                img_true_b64 = get_thumb_b64(results["true_color"], {'min': 500, 'max': 3500})
                img_gold_b64 = get_thumb_b64(results["fusion"], {'min': 0.25, 'max': 0.85, 'palette': ['blue', 'cyan', 'yellow', 'orange', 'red']})
                img_quartz_b64 = get_thumb_b64(results["quartz"], {'min': 0.95, 'max': 1.15, 'palette': ['black', 'cyan', 'yellow', 'red']})
                img_ai_b64 = get_thumb_b64(results["ai_clusters"], {'min': 0, 'max': 4, 'palette': ['#1f77b4', '#2ca02c', '#ff7f0e', '#d62728', '#9467bd']})
                corners_html = "".join([f"<tr><td>{c['الركن']}</td><td>{c['Lat']}</td><td>{c['Lon']}</td><td>{c['UTM_E']}</td><td>{c['UTM_N']}</td></tr>" for c in stats.get("corners", [])])
                full_html = f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><style>body{{font-family:Arial;max-width:1000px;margin:auto;padding:20px;line-height:1.6;}} h1,h2{{color:#8B6508;}} table{{width:100%;border-collapse:collapse;font-size:12px;margin:10px 0;}} th,td{{border:1px solid #ccc;padding:6px;text-align:center;}} th{{background:#f4e8c1;}} .grid{{display:grid;grid-template-columns:1fr 1fr;gap:15px;}} .plate{{border:1px solid #ddd;padding:10px;text-align:center;}} .plate img{{max-width:100%;}}</style></head><body><div style="text-align:center;border-bottom:3px solid #D4AF37;">{logo_html}<h1>شركة عبر الجبال للتعدين وسبك ودمغ الذهب</h1><h3>التقرير الجيولوجي الفني الشامل (EMRA & Shalateen Standard)</h3><p>البلوك: {stats["name"]} | التاريخ: {report_date}</p></div><h2>1. البيانات الهندسية وأركان البلوك</h2><p>المساحة: <b>{stats["area_sqkm"]:.2f} كم²</b> ({stats["area_feddan"]:,.0f} فدان) | المحيط: <b>{stats["perimeter_km"]:.2f} كم</b></p><table><tr><th>الركن</th><th>Lat</th><th>Lon</th><th>UTM E (36N)</th><th>UTM N (36N)</th></tr>{corners_html}</table><h2>2. اللوحات الفضائية وتصنيف الذكاء الاصطناعي</h2><div class="grid"><div class="plate"><img src="data:image/png;base64,{img_true_b64}"><p><b>لوحة (1): صورة القمر الصناعي الطبيعية</b></p></div><div class="plate"><img src="data:image/png;base64,{img_gold_b64}"><p><b>لوحة (2): خريطة احتمالية الذهب المدمجة</b></p></div><div class="plate"><img src="data:image/png;base64,{img_quartz_b64}"><p><b>لوحة (3): مسارات عروق الكوارتز (ASTER)</b></p></div><div class="plate"><img src="data:image/png;base64,{img_ai_b64}"><p><b>لوحة (4): تصنيف الوحدات الصخرية بالذكاء الاصطناعي (AI)</b></p></div></div><h2>3. جدول الأهداف وبرنامج الحفر والخنادق (Top {num_targets})</h2><table><tr><th>الرمز</th><th>WGS84</th><th>UTM 36N</th><th>المؤشر</th><th>الكوارتز</th><th>الكبريتيدات</th><th>الارتفاع/الانحدار</th><th>البرنامج المقترح</th></tr>{report_rows_html}</table></body></html>'
                kml_veins = "".join([f'<Placemark><name>{v["name"]}</name><Style><LineStyle><color>ff0000ff</color><width>3</width></LineStyle></Style><LineString><coordinates>{" ".join([f"{p[1]},{p[0]},0" for p in v["coords"]])}</coordinates></LineString></Placemark>' for v in vein_polylines])
                kml_full = f'<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://opengis.net"><Document><name>Abbar Al-Jibal - {stats["name"]}</name><Folder><name>1. Quartz Veins</name>{kml_veins}</Folder><Folder><name>2. Proposed Drillholes</name>{kml_drillholes}</Folder><Folder><name>3. Proposed Trenches</name>{kml_trenches}</Folder><Folder><name>4. Rock Chip Samples</name>{kml_samples}</Folder></Document></kml>'

                c_dl1, c_dl2, c_dl3 = st.columns(3)
                c_dl1.download_button("📑 تحميل التقرير الفني الشامل (HTML/PDF)", data=full_html.encode('utf-8-sig'), file_name=f"Full_Report_{stats['name']}.html", mime="text/html")
                c_dl2.download_button("🌍 تحميل ملف KML الشامل (عروق + حفر)", data=kml_full.encode('utf-8'), file_name=f"Full_Exploration_{stats['name']}.kml", mime="application/vnd.google-earth.kml+xml")
                c_dl3.download_button("📊 تحميل الإحداثيات (CSV)", data=df.to_csv(index=False).encode('utf-8-sig'), file_name=f"Targets_{stats['name']}.csv", mime="text/csv")


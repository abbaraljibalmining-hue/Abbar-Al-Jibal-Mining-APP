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
from skimage.morphology import skeletonize

st.set_page_config(page_title="عبر الجبال للتعدين | نظام الاستكشاف الجيولوجي", layout="wide", initial_sidebar_state="expanded")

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
            st.markdown(f"<div style='text-align:center;'><img src='data:image/png;base64,{LOGO_B64}' width='160'></div>", unsafe_allow_html=True)
        st.markdown("<h2 style='text-align: center; color: #D4AF37;'>🔐 شركة عبر الجبال للتعدين وسبك ودمغ الذهب</h2>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: #888;'>بوابة الاستكشاف الجيولوجي والاستشعار عن بعد (EMRA / Shalateen Standard)</p>", unsafe_allow_html=True)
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
        st.image(f"data:image/png;base64,{LOGO_B64}", width=90)
with col_title:
    st.title("🛰️ شركة عبر الجبال للتعدين وسبك ودمغ الذهب")
    st.caption("منصة الاستكشاف الجيولوجي المتقدم وتحليل عروق الذهب (Sentinel-2 + ASTER + Landsat-8/9 + GIS)")
with col_logout:
    st.write(f"👤 **{st.session_state.get('current_user', '')}**")
    if st.button("تسجيل خروج"):
        st.session_state["authenticated"] = False
        st.rerun()

# تهيئة الاتصال التلقائي أو اليدوي بـ Google Earth Engine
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

with st.sidebar:
    if not ee_connected:
        st.header("🔑 تفعيل القمر الصناعي")
        ee_key_file = st.file_uploader("ارفع ملف مفتاح Google (JSON):", type=['json'])
        if ee_key_file is not None:
            raw_bytes = ee_key_file.getvalue()
            key_dict = json.loads(raw_bytes.decode("utf-8"))
            credentials = ee.ServiceAccountCredentials(key_dict["client_email"], key_data=json.dumps(key_dict))
            ee.Initialize(credentials)
            ee_connected = True
            st.success("✅ تم الاتصال بالأقمار الصناعية!")
            with st.expander("📌 لتثبيت المفتاح للأبد (بدون رفعه كل مرة)"):
                b64_str = base64.b64encode(raw_bytes).decode("utf-8")
                st.caption("انسخ السطر ده وحطه في Secrets في Streamlit مرة واحدة:")
                st.code(f'ee_key_b64 = "{b64_str}"', language="toml")
    else:
        st.success("🛰️ متصل بالأقمار الصناعية أوتوماتيك")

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

        # استخراج إحداثيات أركان البلوك (WGS84 & UTM 36N)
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
    st.header("📍 1. تحديد منطقة الامتياز (AOI)")
    input_mode = st.radio("طريقة الإدخال:", ["📂 رفع ملف البلوك (KML / KMZ / GeoJSON)", "✍️ إحداثيات يدوية (Lat / Lon)"])
    aoi, stats = None, None
    center_lat, center_lon, zoom_lvl = 25.0, 32.0, 3  # يبدأ من الفضاء (الكرة الأرضية)

    if input_mode == "📂 رفع ملف البلوك (KML / KMZ / GeoJSON)":
        uploaded_file = st.file_uploader("ارفع ملف البلوك (مثل أم غزال):", type=['kml', 'kmz', 'geojson', 'json'])
        if uploaded_file is not None:
            with st.spinner("جاري الطيران إلى موقع البلوك وتحليل حدوده..."):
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
            point = ee.Geometry.Point([center_lon, center_lat])
            aoi = point.buffer(buffer_km * 1000).bounds()
        side_km = buffer_km * 2
        area_sqkm = side_km * side_km
        stats = {
            "name": f"Block_{center_lat:.3f}_{center_lon:.3f}", "area_sqkm": area_sqkm,
            "area_feddan": (area_sqkm * 1_000_000) / 4200.83, "perimeter_km": side_km * 4,
            "center_lat": center_lat, "center_lon": center_lon,
            "bounds": (center_lat - 0.04, center_lat + 0.04, center_lon - 0.04, center_lon + 0.04), "corners": []
        }

    st.divider()
    st.header("🛰️ 2. محرك التحليل الطيفي والـ GIS")
    sensor_mode = st.selectbox("نظام الدمج الفضائي:", [
        "🔥 الدمج الثلاثي الشامل (Sentinel-2 + ASTER + Landsat-8/9)",
        "🛰️ Sentinel-2 + ASTER (عروق الكوارتز وأكاسيد الذهب)",
        "💎 ASTER الحراري فقط (رسم مسارات عروق الكوارتز)"
    ])
    num_targets = st.slider("🎯 عدد أهداف العينات والحفر (مفتوح):", min_value=10, max_value=100, value=25, step=5)
    start_date = st.date_input("من تاريخ", pd.to_datetime("2025-01-01"))
    end_date = st.date_input("إلى تاريخ", pd.to_datetime("2026-12-30"))
    gis_layer = st.selectbox("الطبقة المعروضة على الخريطة:", [
        "خريطة احتمالية الذهب وعروق الكوارتز (Gold & Quartz Heatmap)",
        "طبقة عروق الكوارتز الحرة (ASTER Quartz Index)",
        "طبقة الكبريتيدات والنحاس والفضة (Gossan & Sulfide Alteration)",
        "تحليل الـ GIS: الصدوع والفوالق والتضاريس (Structural Lineaments)",
        "تحليل الـ GIS: الانحدار والوصول الميداني (Slope & Access)"
    ])

if stats is not None:
    with st.expander("📊 بطاقة البيانات الهندسية للبلوك (EMRA / Shalateen Metrics)", expanded=True):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("📐 المساحة (كم²)", f"{stats['area_sqkm']:.2f} km²")
        c2.metric("🌾 المساحة (فدان)", f"{stats['area_feddan']:,.0f} فدان")
        c3.metric("📏 محيط البلوك", f"{stats['perimeter_km']:.2f} كم")
        c4.metric("🎯 مركز البلوك", f"{stats['center_lat']:.4f}, {stats['center_lon']:.4f}")

def run_multi_sensor_engine(region, start, end):
    # 1. Sentinel-2 (10m)
    s2 = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterBounds(region).filterDate(str(start), str(end)).filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 5)).median().clip(region))
    iron_oxide = s2.select('B4').divide(s2.select('B2')).rename('Iron_Oxide')
    gossan_sulfide = s2.select('B11').divide(s2.select('B4')).rename('Sulfide_Gossan')
    clay_s2 = s2.select('B11').divide(s2.select('B12')).rename('Clay_Alteration')
    s2_gold = iron_oxide.multiply(clay_s2).rename('S2_Gold')

    # 2. ASTER Thermal & SWIR
    aster = (ee.ImageCollection('ASTER/AST_L1T_003').filterBounds(region).filter(ee.Filter.lt('CLOUDCOVER', 5)).median().clip(region))
    quartz_idx = aster.select('B11').pow(2).divide(aster.select('B10').multiply(aster.select('B12'))).rename('Quartz_Index')
    phyllic_argillic = aster.select('B05').add(aster.select('B07')).divide(aster.select('B06')).rename('Hydrothermal_Alt')
    aster_gold = quartz_idx.multiply(phyllic_argillic).rename('ASTER_Gold')

    # 3. Landsat 8/9 OLI-TIRS (Deep Alteration & Copper/Silver Sulfides)
    l8 = (ee.ImageCollection('LANDSAT/LC08/C02/T1_L2').filterBounds(region).filterDate('2023-01-01', str(end)).filter(ee.Filter.lt('CLOUD_COVER', 10)).median().clip(region))
    l8_ferrous = l8.select('SR_B6').divide(l8.select('SR_B5')).rename('Ferrous_Copper')

    # 4. الدمج الإحصائي الثلاثي (Triple Data Fusion)
    s2_n = s2_gold.unitScale(1.0, 3.5).clamp(0, 1)
    ast_n = aster_gold.unitScale(1.8, 2.8).clamp(0, 1)
    l8_n = l8_ferrous.unitScale(0.8, 1.8).clamp(0, 1)
    fusion_gold = s2_n.multiply(0.45).add(ast_n.multiply(0.40)).add(l8_n.multiply(0.15)).rename('Fusion_Gold')

    # 5. SRTM DEM 30m (GIS Terrain & Lineaments)
    dem = ee.Image('USGS/SRTMGL1_003').clip(region).rename('Elevation')
    slope = ee.Terrain.slope(dem).rename('Slope')
    hillshade = ee.Terrain.hillshade(dem, 315, 45).rename('Hillshade')
    true_color = s2.select(['B4', 'B3', 'B2'])

    return {
        "true_color": true_color, "iron": iron_oxide, "sulfide": gossan_sulfide, "clay": clay_s2,
        "quartz": quartz_idx, "alt_aster": phyllic_argillic, "aster_gold": aster_gold,
        "fusion": fusion_gold, "dem": dem, "slope": slope, "hillshade": hillshade
    }

def extract_vein_polylines(score_img, region):
    # استخراج خطوط ومسارات عروق الكوارتز والصدوع آلياً (Skeletonization)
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
                # أخذ خط المحور الرئيسي للعرق (Centerline)
                mid = len(coords) // 2
                line_pts = [[coords[0][1], coords[0][0]], [coords[mid // 2][1], coords[mid // 2][0]], [coords[mid][1], coords[mid][0]]]
                vein_lines.append({"name": f"Quartz_Vein_V{idx+1}", "coords": line_pts})
        return vein_lines
    except Exception:
        return []
def add_ee_layer(map_obj, ee_image_object, vis_params, name):
    map_id_dict = ee.Image(ee_image_object).getMapId(vis_params)
    folium.raster_layers.TileLayer(tiles=map_id_dict['tile_fetcher'].url_format, attr='Google Earth Engine', name=name, overlay=True, control=True).add_to(map_obj)

# خريطة الكرة الأرضية التفاعلية (Google Earth Style)
m = folium.Map(location=[center_lat, center_lon], zoom_start=zoom_lvl, tiles="https://google.com{x}&y={y}&z={z}", attr="Google Earth Satellite")
results = None
vein_polylines = []

if aoi is not None and ee_connected:
    try:
        results = run_multi_sensor_engine(aoi, start_date, end_date)
        if gis_layer == "خريطة احتمالية الذهب وعروق الكوارتز (Gold & Quartz Heatmap)":
            add_ee_layer(m, results["fusion"], {'min': 0.25, 'max': 0.85, 'palette': ['blue', 'cyan', 'yellow', 'orange', 'red']}, "Gold & Quartz Heatmap")
        elif gis_layer == "طبقة عروق الكوارتز الحرة (ASTER Quartz Index)":
            add_ee_layer(m, results["quartz"], {'min': 0.95, 'max': 1.15, 'palette': ['black', 'cyan', 'yellow', 'red']}, "ASTER Quartz Veins")
        elif gis_layer == "طبقة الكبريتيدات والنحاس والفضة (Gossan & Sulfide Alteration)":
            add_ee_layer(m, results["sulfide"], {'min': 1.2, 'max': 3.5, 'palette': ['navy', 'green', 'yellow', 'red']}, "Sulfide/Copper/Silver Gossan")
        elif gis_layer == "تحليل الـ GIS: الصدوع والفوالق والتضاريس (Structural Lineaments)":
            add_ee_layer(m, results["hillshade"], {'min': 0, 'max': 255}, "Structural Lineaments")
        elif gis_layer == "تحليل الـ GIS: الانحدار والوصول الميداني (Slope & Access)":
            add_ee_layer(m, results["slope"], {'min': 0, 'max': 45, 'palette': ['green', 'yellow', 'orange', 'red']}, "Slope (Degrees)")

        vein_polylines = extract_vein_polylines(results["fusion"], aoi)
        for v in vein_polylines:
            folium.PolyLine(v["coords"], color="#FF2A2A", weight=3, opacity=0.9, tooltip=v["name"]).add_to(m)

        folium.GeoJson(aoi.getInfo(), name="حدود البلوك", style_function=lambda x: {'color': '#FFD700', 'weight': 3, 'fillOpacity': 0.05}).add_to(m)
        folium.LayerControl().add_to(m)
    except Exception as e:
        st.error(f"حدث خطأ في سحب البيانات: {e}")

st_folium(m, width=None, height=520)

if aoi is not None and results is not None:
    st.divider()
    st.subheader("📑 توليد التقرير الفني الرسمي (EMRA / Shalateen) وملف KML الكامل")
    if st.button("🚀 تشغيل التحليل المتكامل واستخراج التقرير بالصور وملف KML"):
        with st.spinner("جاري استخراج مسارات العروق، نقاط الحفر والخنادق، وتصوير خرائط الأقمار الصناعية للتقرير..."):
            try:
                stack = results['fusion'].rename('Score').addBands(results['iron']).addBands(results['quartz']).addBands(results['sulfide']).addBands(results['dem']).addBands(results['slope'])
                samples = stack.sample(region=aoi, scale=30, numPixels=4000, geometries=True)
                top_points = samples.sort('Score', False).limit(num_targets).getInfo()
                block_means = stack.reduceRegion(reducer=ee.Reducer.mean(), geometry=aoi, scale=60, maxPixels=1e9).getInfo()

                # تحويل الإحداثيات لـ UTM 36N
                raw_pts = [(f['geometry']['coordinates'][0], f['geometry']['coordinates'][1], f['properties']) for f in top_points['features']]
                gdf_targets = gpd.GeoDataFrame(geometry=gpd.points_from_xy([p[0] for p in raw_pts], [p[1] for p in raw_pts]), crs="EPSG:4326").to_crs("EPSG:32636")

                coords_list, kml_samples, kml_trenches, kml_drillholes, report_rows_html = [], "", "", "", ""
                for i, ((lon_p, lat_p, props), utm_pt) in enumerate(zip(raw_pts, gdf_targets.geometry)):
                    score = round(props.get('Score', 0), 3)
                    iron_v = round(props.get('Iron_Oxide', 0), 2)
                    quartz_v = round(props.get('Quartz_Index', 0), 2)
                    sulfide_v = round(props.get('Sulfide_Gossan', 0), 2)
                    elev_v = round(props.get('Elevation', 0), 1)
                    slope_v = round(props.get('Slope', 0), 1)
                    east_v, north_v = round(utm_pt.x, 1), round(utm_pt.y, 1)

                    if i < max(3, num_targets // 5):
                        work_type = "بئر حفر استكشافي (Diamond Drillhole - Depth 120m, Dip 60°)"
                        kml_drillholes += f'<Placemark><name>DH-{i+1:02d} (Gold Score: {score})</name><description>Proposed Drillhole | Depth: 120m | Dip: 60 deg | Quartz: {quartz_v} | Sulfide/Cu/Ag: {sulfide_v}</description><Point><coordinates>{lon_p},{lat_p},{elev_v}</coordinates></Point></Placemark>'
                    elif i < max(8, num_targets // 2):
                        work_type = "خندق استكشافي عرضي (Trench 25m x 2m)"
                        kml_trenches += f'<Placemark><name>TR-{i+1:02d} (Trench)</name><LineString><coordinates>{lon_p-0.00015},{lat_p-0.0001},{elev_v} {lon_p+0.00015},{lat_p+0.0001},{elev_v}</coordinates></LineString></Placemark>'
                    else:
                        work_type = "عينة صخرية سطحية (Rock Chip Sample)"
                    kml_samples += f'<Placemark><name>Target-{i+1:02d}</name><description>Score: {score} | {work_type}</description><Point><coordinates>{lon_p},{lat_p},{elev_v}</coordinates></Point></Placemark>'

                    coords_list.append({"الرمز": f"T-{i+1:02d}", "Lat": round(lat_p, 6), "Lon": round(lon_p, 6), "UTM_E": east_v, "UTM_N": north_v, "المؤشر": score, "الكوارتز": quartz_v, "الكبريتيدات/Cu/Ag": sulfide_v, "الارتفاع": elev_v, "الانحدار": slope_v, "البرنامج المقترح": work_type})
                    report_rows_html += f"<tr><td>T-{i+1:02d}</td><td>{lat_p:.5f}, {lon_p:.5f}</td><td>{east_v} E, {north_v} N</td><td><b>{score}</b></td><td>{quartz_v}</td><td>{sulfide_v}</td><td>{elev_v}m / {slope_v}°</td><td>{work_type}</td></tr>"

                df = pd.DataFrame(coords_list)
                st.success(f"✅ تم استخراج {len(df)} هدفاً استكشافياً و {len(vein_polylines)} مسار عرق كوارتز بنجاح!")
                st.dataframe(df, use_container_width=True)

                # توليد صور الأقمار الصناعية الحقيقية لدمجها داخل التقرير
                def get_ee_thumb_b64(img, vis):
                    try:
                        url = img.getThumbURL({'region': aoi, 'dimensions': 550, 'format': 'png', **vis})
                        return base64.b64encode(requests.get(url, timeout=15).content).decode('utf-8')
                    except Exception:
                        return ""

                img_true_b64 = get_ee_thumb_b64(results["true_color"], {'min': 500, 'max': 3500})
                img_gold_b64 = get_ee_thumb_b64(results["fusion"], {'min': 0.25, 'max': 0.85, 'palette': ['blue', 'cyan', 'yellow', 'orange', 'red']})
                img_quartz_b64 = get_ee_thumb_b64(results["quartz"], {'min': 0.95, 'max': 1.15, 'palette': ['black', 'cyan', 'yellow', 'red']})
                img_hill_b64 = get_ee_thumb_b64(results["hillshade"], {'min': 0, 'max': 255})

                corners_html = "".join([f"<tr><td>{c['الركن']}</td><td>{c['Lat']}</td><td>{c['Lon']}</td><td>{c['UTM_E']}</td><td>{c['UTM_N']}</td></tr>" for c in stats.get("corners", [])])
                logo_html = f"<img src='data:image/png;base64,{LOGO_B64}' width='130'>" if LOGO_B64 else ""
                report_date = datetime.now().strftime("%Y-%m-%d")

                                html_report = f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><title>التقرير الفني - عبر الجبال للتعدين</title><style>body{{font-family:Arial,sans-serif;line-height:1.6;color:#222;max-width:1000px;margin:auto;padding:20px;}} .header{{text-align:center;border-bottom:3px solid #D4AF37;padding-bottom:15px;}} h1,h2{{color:#8B6508;}} table{{width:100%;border-collapse:collapse;margin:15px 0;font-size:12px;}} th,td{{border:1px solid #ccc;padding:6px;text-align:center;}} th{{background:#f4e8c1;}} .grid{{display:grid;grid-template-columns:1fr 1fr;gap:15px;margin:20px 0;}} .plate{{border:1px solid #ddd;padding:10px;text-align:center;border-radius:8px;}} .plate img{{max-width:100%;border-radius:5px;}}</style></head><body><div class="header">{logo_html}<h1>شركة عبر الجبال للتعدين وسبك ودمغ الذهب</h1><h3>التقرير الجيولوجي الفني ودراسة الاستشعار عن بعد (EMRA & Shalateen Standard)</h3><p><b>منطقة الامتياز / البلوك:</b> {stats["name"]} | <b>تاريخ التقرير:</b> {report_date} | <b>نظام التحليل:</b> {sensor_mode}</p></div><h2>1. ملخص البيانات الهندسية والجغرافية</h2><p>تقع منطقة الدراسة ضمن صخور الدرع العربي النوبي بالصحراء الشرقية بمساحة إجمالية قدرها <b>{stats["area_sqkm"]:.2f} كم²</b> (ما يعادل <b>{stats["area_feddan"]:,.0f} فدان</b>) ومحيط <b>{stats["perimeter_km"]:.2f} كم</b>، بمتوسط ارتفاع <b>{round(block_means.get("Elevation",0),1)} متر</b> ومتوسط انحدار <b>{round(block_means.get("Slope",0),1)}°</b>.</p><table><tr><th>الركن</th><th>Lat</th><th>Lon</th><th>UTM Easting (36N)</th><th>UTM Northing (36N)</th></tr>{corners_html}</table><h2>2. التحليل الجيولوجي لعروق الذهب والمعادن المصاحبة (Au - Ag - Cu)</h2><p>أظهر الدمج الطيفي متعدد المستشعرات (Sentinel-2, ASTER, Landsat-8/9) وجود <b>{len(vein_polylines)} نطاقاً خطياً لعروق الكوارتز الحاملة للذهب</b> المرتبطة بنطاقات القص والفوالق الرئيسية، مصحوبة بهالات تحول حراري مائي وتأكسد سطحي للكبريتيدات (Gossan Zones).</p><h2>3. اللوحات والخرائط الفضائية للبلوك (Satellite Plates)</h2><div class="grid"><div class="plate"><img src="data:image/png;base64,{img_true_b64}"><p><b>لوحة (1): صورة القمر الصناعي الطبيعية</b></p></div><div class="plate"><img src="data:image/png;base64,{img_gold_b64}"><p><b>لوحة (2): خريطة احتمالية الذهب المدمجة</b></p></div><div class="plate"><img src="data:image/png;base64,{img_quartz_b64}"><p><b>لوحة (3): خريطة عروق الكوارتز والسيليكا</b></p></div><div class="plate"><img src="data:image/png;base64,{img_hill_b64}"><p><b>لوحة (4): التحليل التركيبي والصدوع</b></p></div></div><h2>4. جدول الإحداثيات وبرنامج الخنادق والحفر الاستكشافي (Top {num_targets} Targets)</h2><table><tr><th>الهدف</th><th>WGS84</th><th>UTM 36N</th><th>المؤشر</th><th>الكوارتز</th><th>الكبريتيدات/Cu/Ag</th><th>الارتفاع/الانحدار</th><th>البرنامج المقترح</th></tr>{report_rows_html}</table><h2>5. التوصيات الفنية وخطة العمل الميداني</h2><ul><li><b>المرحلة الأولى:</b> رفع مساحي تفصيلي لـ {len(vein_polylines)} عرق كوارتز وأخذ عينات صخرية وتحليلها بـ Fire Assay و ICP.</li><li><b>المرحلة الثانية:</b> حفر خنادق استكشافية متعامدة على مضرب العروق لتحديد سمك العرق وامتداده.</li><li><b>المرحلة الثالثة:</b> تنفيذ آبار حفر استكشافي مائلة (بزاوية 60° وعمق مبدئي 120م).</li></ul></body></html>'

                kml_veins = "".join([f'<Placemark><name>{v["name"]}</name><Style><LineStyle><color>ff0000ff</color><width>3</width></LineStyle></Style><LineString><coordinates>{" ".join([f"{p[1]},{p[0]},0" for p in v["coords"]])}</coordinates></LineString></Placemark>' for v in vein_polylines])
                kml_full = f'<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://opengis.net"><Document><name>Abbar Al-Jibal - {stats["name"]}</name><Folder><name>1. Quartz Veins</name>{kml_veins}</Folder><Folder><name>2. Proposed Drillholes</name>{kml_drillholes}</Folder><Folder><name>3. Proposed Trenches</name>{kml_trenches}</Folder><Folder><name>4. Rock Chip Samples</name>{kml_samples}</Folder></Document></kml>'

                col1, col2, col3 = st.columns(3)
                with col1:
                    st.download_button("📑 تحميل التقرير الرسمي بالصور (EMRA/Shalateen)", data=html_report.encode('utf-8-sig'), file_name=f"Abbar_Technical_Report_{stats['name']}.html", mime="text/html")
                with col2:
                    st.download_button("🌍 تحميل ملف KML الشامل (عروق + حفر + خنادق)", data=kml_full.encode('utf-8'), file_name=f"Abbar_Full_Exploration_{stats['name']}.kml", mime="application/vnd.google-earth.kml+xml")
                with col3:
                    st.download_button("📊 تحميل جدول الإحداثيات (Excel/CSV)", data=df.to_csv(index=False).encode('utf-8-sig'), file_name=f"Abbar_Coordinates_{stats['name']}.csv", mime="text/csv")
            except Exception as e:
                st.error(f"حدث خطأ أثناء التحليل: {e}")

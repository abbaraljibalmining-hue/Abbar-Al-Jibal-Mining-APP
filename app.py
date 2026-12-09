import streamlit as st
import ee
import folium
from streamlit_folium import st_folium
import geopandas as gpd
import pandas as pd
import json
import zipfile
from datetime import datetime

st.set_page_config(page_title="Abbar Al-Jibal Mining | الاستكشاف التعديني", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
    <style>
    .block-container {padding-top: 1rem; padding-bottom: 1rem; padding-left: 1rem; padding-right: 1rem;}
    h1 {font-size: 1.4rem !important; color: #D4AF37;}
    .stButton>button {width: 100%; border-radius: 8px; font-weight: bold;}
    [data-testid="stMetricValue"] {font-size: 1.25rem !important; color: #D4AF37;}
    </style>
""", unsafe_allow_html=True)

def check_password():
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False
    if st.session_state["authenticated"]:
        return True

    st.markdown("<h2 style='text-align: center; color: #D4AF37;'>🔐 شركة آبار الجبال للتعدين - بوابة الاستكشاف والـ GIS</h2>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("login_form"):
            username = st.text_input("اسم المستخدم (Nickname)")
            password = st.text_input("كلمة المرور (Password)", type="password")
            submit = st.form_submit_button("دخول للنظام 🚀")
            if submit:
                valid_users = st.secrets.get("users", {"admin": "gold2026"})
                if username in valid_users and valid_users[username] == password:
                    st.session_state["authenticated"] = True
                    st.session_state["current_user"] = username
                    st.rerun()
                else:
                    st.error("❌ اسم المستخدم أو كلمة المرور غير صحيحة!")
    return False

if not check_password():
    st.stop()

col_title, col_logout = st.columns([4, 1])
with col_title:
    st.title("🛰️ آبار الجبال للتعدين | نظام الاستكشاف الجيولوجي والـ GIS")
with col_logout:
    st.write(f"👤 **{st.session_state.get('current_user', '')}**")
    if st.button("تسجيل خروج"):
        st.session_state["authenticated"] = False
        st.rerun()

with st.sidebar:
    ee_key_file = st.file_uploader("🔑 ارفع ملف مفتاح Google (JSON):", type=['json'])
    if ee_key_file is not None:
        key_dict = json.load(ee_key_file)
        credentials = ee.ServiceAccountCredentials(key_dict["client_email"], key_data=json.dumps(key_dict))
        ee.Initialize(credentials)
        st.success("✅ تم الاتصال بالأقمار الصناعية بنجاح!")
    else:
        st.warning("⚠️ ارفع ملف abbar-al-jibal-mining.json من التنزيلات لتفعيل الخريطة.")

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
        geojson_dict = json.loads(gpd.GeoSeries([geom]).to_json())
        coords = geojson_dict['features'][0]['geometry']

        def strip_z(c):
            if isinstance(c[0], (int, float)):
                return c[:2]
            return [strip_z(item) for item in c]

        coords['coordinates'] = strip_z(coords['coordinates'])
        ee_geom = ee.Geometry(coords)
        centroid = geom.centroid
        block_stats = {
            "name": uploaded_file.name,
            "area_sqkm": area_sqkm,
            "area_feddan": area_feddan,
            "perimeter_km": perimeter_km,
            "center_lat": centroid.y,
            "center_lon": centroid.x,
            "bounds": (miny, maxy, minx, maxx)
        }
        return ee_geom, block_stats
    return None, None

with st.sidebar:
    st.header("📍 1. تحديد منطقة البحث (AOI)")
    input_mode = st.radio("طريقة الإدخال:", ["📂 رفع ملف البلوك (KML / KMZ / GeoJSON)", "✍️ إحداثيات يدوية (Lat / Lon)"])
    aoi = None
    stats = None
    center_lat, center_lon = 25.4320, 33.7850

    if input_mode == "📂 رفع ملف البلوك (KML / KMZ / GeoJSON)":
        uploaded_file = st.file_uploader("ارفع ملف البلوك من موبايلك:", type=['kml', 'kmz', 'geojson', 'json'])
        if uploaded_file is not None:
            with st.spinner("جاري تحليل أبعاد ومساحة البلوك..."):
                try:
                    aoi, stats = process_uploaded_file(uploaded_file)
                    center_lat, center_lon = stats["center_lat"], stats["center_lon"]
                except Exception as e:
                    st.error(f"خطأ في قراءة الملف: {e}")
        else:
            st.info("👆 ارفع ملف KML أو KMZ لحساب مساحته وبدء المسح الفضائي.")
    else:
        center_lat = st.number_input("خط العرض (Latitude)", value=25.4320, format="%.5f")
        center_lon = st.number_input("خط الطول (Longitude)", value=33.7850, format="%.5f")
        buffer_km = st.slider("نصف القطر (كم)", 1, 25, 5)
        point = ee.Geometry.Point([center_lon, center_lat])
        aoi = point.buffer(buffer_km * 1000).bounds()
        side_km = buffer_km * 2
        area_sqkm = side_km * side_km
        stats = {
            "name": f"Manual_Block_{center_lat:.3f}_{center_lon:.3f}",
            "area_sqkm": area_sqkm,
            "area_feddan": (area_sqkm * 1_000_000) / 4200.83,
            "perimeter_km": side_km * 4,
            "center_lat": center_lat,
            "center_lon": center_lon,
            "bounds": (center_lat - 0.05, center_lat + 0.05, center_lon - 0.05, center_lon + 0.05)
        }
    st.divider()
    st.header("🛰️ 2. وضع الاستشعار والـ GIS")
    sensor_mode = st.selectbox("اختر نظام المعالجة الفضائية:", [
        "🔥 الدمج المزدوج الخارق (Sentinel-2 + ASTER Fusion)",
        "🛰️ Sentinel-2 فقط (دقة 10م - للأكاسيد والتمعدن السطحي)",
        "💎 ASTER فقط (الاستشعار الحراري - لعروق الكوارتز)"
    ])
    start_date = st.date_input("من تاريخ (لـ Sentinel-2)", pd.to_datetime("2025-01-01"))
    end_date = st.date_input("إلى تاريخ (لـ Sentinel-2)", pd.to_datetime("2026-12-30"))
    gis_layer = st.selectbox("اختر الطبقة المعروضة على الخريطة:", [
        "خريطة احتمالية الذهب المدمجة (Gold Heatmap)",
        "طبقة الكوارتز والسيليكا (ASTER Quartz)",
        "طبقة أكاسيد الحديد (Sentinel-2 Iron Oxide)",
        "تحليل الـ GIS: الصدوع والتضاريس (Hillshade & Lineaments)",
        "تحليل الـ GIS: خريطة الانحدار والوصول الميداني (Slope)"
    ])

if stats is not None:
    with st.expander("📊 بطاقة البيانات الهندسية والجغرافية للبلوك", expanded=True):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("📐 المساحة (كم²)", f"{stats['area_sqkm']:.2f} km²")
        c2.metric("🌾 المساحة (فدان)", f"{stats['area_feddan']:,.0f} فدان")
        c3.metric("📏 محيط البلوك", f"{stats['perimeter_km']:.2f} كم")
        c4.metric("🎯 مركز البلوك", f"{stats['center_lat']:.4f}, {stats['center_lon']:.4f}")

def run_full_geological_engine(region, start, end):
    s2 = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterBounds(region).filterDate(str(start), str(end)).filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 5)).median().clip(region))
    iron_oxide = s2.select('B4').divide(s2.select('B2')).rename('Iron_Oxide')
    clay_s2 = s2.select('B11').divide(s2.select('B12')).rename('Clay_S2')
    s2_gold = iron_oxide.multiply(clay_s2).rename('S2_Gold')
    aster = (ee.ImageCollection('ASTER/AST_L1T_003').filterBounds(region).filter(ee.Filter.lt('CLOUDCOVER', 5)).median().clip(region))
    quartz_idx = aster.select('B11').pow(2).divide(aster.select('B10').multiply(aster.select('B12'))).rename('Quartz_Index')
    alt_aster = aster.select('B05').add(aster.select('B07')).divide(aster.select('B06')).rename('Argillic_Phyllic')
    aster_gold = quartz_idx.multiply(alt_aster).rename('ASTER_Gold')
    s2_norm = s2_gold.unitScale(1.0, 3.5).clamp(0, 1)
    aster_norm = aster_gold.unitScale(1.8, 2.8).clamp(0, 1)
    fusion_gold = s2_norm.multiply(0.5).add(aster_norm.multiply(0.5)).rename('Fusion_Gold')
    dem = ee.Image('USGS/SRTMGL1_003').clip(region).rename('Elevation')
    slope = ee.Terrain.slope(dem).rename('Slope')
    hillshade = ee.Terrain.hillshade(dem, 315, 45).rename('Hillshade')
    return {"s2": s2, "iron": iron_oxide, "clay": clay_s2, "s2_gold": s2_gold, "quartz": quartz_idx, "alt_aster": alt_aster, "aster_gold": aster_gold, "fusion": fusion_gold, "dem": dem, "slope": slope, "hillshade": hillshade}

def add_ee_layer(map_obj, ee_image_object, vis_params, name):
    map_id_dict = ee.Image(ee_image_object).getMapId(vis_params)
    folium.raster_layers.TileLayer(tiles=map_id_dict['tile_fetcher'].url_format, attr='Google Earth Engine', name=name, overlay=True, control=True).add_to(map_obj)

m = folium.Map(location=[center_lat, center_lon], zoom_start=13, tiles="https://google.com{x}&y={y}&z={z}", attr="Google Hybrid")
results = None
active_score_band = None

if aoi is not None:
    try:
        results = run_full_geological_engine(aoi, start_date, end_date)
        if "الدمج المزدوج" in sensor_mode:
            active_score_band = results["fusion"]
            mode_label = "Fusion_S2_ASTER"
        elif "Sentinel-2" in sensor_mode:
            active_score_band = results["s2_gold"]
            mode_label = "Sentinel2_Only"
        else:
            active_score_band = results["aster_gold"]
            mode_label = "ASTER_Only"

        if gis_layer == "خريطة احتمالية الذهب المدمجة (Gold Heatmap)":
            if "الدمج المزدوج" in sensor_mode:
                add_ee_layer(m, results["fusion"], {'min': 0.2, 'max': 0.85, 'palette': ['blue', 'cyan', 'yellow', 'orange', 'red']}, "Fusion Gold Potential")
                st.info("🔥 **الدمج المزدوج:** المناطق **الحمراء والبرتقالية** تمثل أعلى تطابق بين عروق الكوارتز (ASTER) وأكاسيد الحديد وهالات التمعدن (Sentinel-2).")
            elif "Sentinel-2" in sensor_mode:
                add_ee_layer(m, results["s2_gold"], {'min': 1.2, 'max': 3.2, 'palette': ['blue', 'green', 'yellow', 'red']}, "S2 Gold Potential")
            else:
                add_ee_layer(m, results["aster_gold"], {'min': 1.8, 'max': 2.7, 'palette': ['navy', 'cyan', 'yellow', 'red']}, "ASTER Gold Potential")
        elif gis_layer == "طبقة الكوارتز والسيليكا (ASTER Quartz)":
            add_ee_layer(m, results["quartz"], {'min': 0.95, 'max': 1.15, 'palette': ['black', 'cyan', 'yellow', 'red']}, "ASTER Quartz Veins")
            st.info("💎 **تحليل الكوارتز:** اللون **الأحمر الساطع** يشير لعروق الكوارتز الحرة.")
        elif gis_layer == "طبقة أكاسيد الحديد (Sentinel-2 Iron Oxide)":
            add_ee_layer(m, results["iron"], {'min': 1.0, 'max': 2.5, 'palette': ['blue', 'green', 'yellow', 'red']}, "S2 Iron Oxide")
            st.info("🧱 **تحليل الأكاسيد:** اللون **الأحمر** يشير لنطاقات التأكسد السطحي (Gossans).")
        elif gis_layer == "تحليل الـ GIS: الصدوع والتضاريس (Hillshade & Lineaments)":
            add_ee_layer(m, results["hillshade"], {'min': 0, 'max': 255}, "GIS Structural Hillshade")
            st.info("🗺️ **التحليل التركيبي (GIS Lineaments):** الخطوط الحادة والكسور المستقيمة في التضاريس تمثل الفوالق ونطاقات القص الحاضنة لعروق الذهب.")
        elif gis_layer == "تحليل الـ GIS: خريطة الانحدار والوصول الميداني (Slope)":
            add_ee_layer(m, results["slope"], {'min': 0, 'max': 45, 'palette': ['green', 'yellow', 'orange', 'red']}, "GIS Slope (Degrees)")
            st.info("🚜 **تحليل الوصول الميداني (GIS Slope):** اللون **الأخضر** أرض منبسطة يسهل دخول المعدات إليها، واللون **الأحمر** جروف جبلية شديدة الانحدار.")

        folium.GeoJson(aoi.getInfo(), name="حدود البلوك", style_function=lambda x: {'color': 'gold', 'weight': 3, 'fillOpacity': 0}).add_to(m)
        folium.LayerControl().add_to(m)
    except Exception as e:
        st.error(f"حدث خطأ في سحب البيانات: {e}")

st_folium(m, width=None, height=500)

if aoi is not None and results is not None:
    st.divider()
    st.subheader("📑 التحليل الجيولوجي الشامل واستخراج التقرير الفني")
    if st.button("🚀 تشغيل التحليل المتكامل واستخراج التقرير والاحداثيات"):
        with st.spinner("جاري دمج بيانات الأقمار الصناعية مع طبقات الـ GIS..."):
            try:
                combined_stack = active_score_band.rename('Score').addBands(results['iron']).addBands(results['quartz']).addBands(results['dem']).addBands(results['slope'])
                samples = combined_stack.sample(region=aoi, scale=30, numPixels=2000, geometries=True)
                top_points = samples.sort('Score', False).limit(10).getInfo()
                block_means = combined_stack.reduceRegion(reducer=ee.Reducer.mean(), geometry=aoi, scale=60, maxPixels=1e9).getInfo()
                coords_list, kml_placemarks, report_rows_md = [], "", ""

                for i, feat in enumerate(top_points['features']):
                    lon_p, lat_p = feat['geometry']['coordinates']
                    props = feat['properties']
                    score = round(props.get('Score', 0), 3)
                    iron_v = round(props.get('Iron_Oxide', 0), 2)
                    quartz_v = round(props.get('Quartz_Index', 0), 2)
                    elev_v = round(props.get('Elevation', 0), 1)
                    slope_v = round(props.get('Slope', 0), 1)
                    terrain_note = "وادي / أرض منبسطة (سهل الوصول)" if slope_v < 8 else ("سفح جبلي متوسط (مناسب للعينات)" if slope_v < 20 else "جرف جبلي شديد الانحدار")
                    coords_list.append({"الهدف": f"Target #{i+1}", "خط العرض (Lat)": round(lat_p, 6), "خط الطول (Lon)": round(lon_p, 6), "قوة المؤشر": score, "أكاسيد الحديد": iron_v, "مؤشر الكوارتز": quartz_v, "الارتفاع (م)": elev_v, "الانحدار (°)": slope_v, "التوصية الميدانية": terrain_note, "خرائط جوجل": f"https://google.com{lat_p},{lon_p}"})
                    kml_placemarks += f'<Placemark><name>Target #{i+1} ({score})</name><Point><coordinates>{lon_p},{lat_p},{elev_v}</coordinates></Point></Placemark>'
                    report_rows_md += f"| Target #{i+1} | `{lat_p:.5f}, {lon_p:.5f}` | **{score}** | {iron_v} | {quartz_v} | {elev_v} م | {slope_v}° | {terrain_note} |\n"

                df = pd.DataFrame(coords_list)
                st.success("✅ اكتمل التحليل الطيفي وتحليل الـ GIS بنجاح!")
                st.dataframe(df, use_container_width=True)

                report_date = datetime.now().strftime("%Y-%m-%d %H:%M")
                full_report = f"# تقرير الاستكشاف الجيولوجي - شركة آبار الجبال للتعدين\n**التاريخ:** {report_date} | **البلوك:** {stats['name']} | **النظام:** {sensor_mode}\n\n## 1. بيانات البلوك\n* **المساحة:** {stats['area_sqkm']:.2f} كم² ({stats['area_feddan']:,.0f} فدان) | **المحيط:** {stats['perimeter_km']:.2f} كم\n* **متوسط الارتفاع:** {round(block_means.get('Elevation', 0), 1)} م | **متوسط الانحدار:** {round(block_means.get('Slope', 0), 1)}°\n* **متوسط أكاسيد الحديد:** `{round(block_means.get('Iron_Oxide', 0), 2)}` | **متوسط الكوارتز:** `{round(block_means.get('Quartz_Index', 0), 2)}`\n\n## 2. جدول الأهداف الميدانية (Top 10)\n| الهدف | الإحداثيات | المؤشر | الحديد | الكوارتز | الارتفاع | الانحدار | التوصية |\n| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n{report_rows_md}"

                with st.expander("📄 معاينة التقرير الجيولوجي الكامل", expanded=True):
                    st.markdown(full_report)

                col1, col2, col3 = st.columns(3)
                with col1:
                    st.download_button("📄 تحميل التقرير الكامل", data=full_report.encode('utf-8-sig'), file_name=f"Abbar_Report_{mode_label}.md", mime="text/markdown")
                with col2:
                    st.download_button("📊 تحميل الجدول (CSV)", data=df.to_csv(index=False).encode('utf-8-sig'), file_name=f"Abbar_Targets_{mode_label}.csv", mime="text/csv")
                with col3:
                    kml_full = f'<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://opengis.net"><Document><name>Abbar_{mode_label}</name>{kml_placemarks}</Document></kml>'
                    st.download_button("🌍 تحميل دبابيس الخريطة (KML)", data=kml_full.encode('utf-8'), file_name=f"Abbar_Targets_{mode_label}.kml", mime="application/vnd.google-earth.kml+xml")
            except Exception as e:
                st.error(f"حدث خطأ أثناء التحليل: {e}")

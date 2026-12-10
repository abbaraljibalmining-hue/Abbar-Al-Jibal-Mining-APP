import io
import math
import zipfile
from datetime import date, timedelta
from html import escape

import folium
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, shape
from shapely.ops import unary_union
from streamlit_folium import st_folium

# محاولة استيراد مكتبات اختيارية بأمان
try:
    import openpyxl
    HAS_OPENPYXL = True
except Exception:
    HAS_OPENPYXL = False

try:
    import pypdf
    HAS_PYPDF = True
except Exception:
    HAS_PYPDF = False

try:
    from fastkml import kml as fastkml_lib
    HAS_FASTKML = True
except Exception:
    HAS_FASTKML = False

try:
    import ee
    HAS_EE = True
except Exception:
    HAS_EE = False

try:
    from google import genai
    HAS_GENAI = True
except Exception:
    HAS_GENAI = False


# ==========================================
# إعدادات الصفحة والهوية البصرية
# ==========================================
st.set_page_config(
    page_title="عبر الجبال للتعدين | منصة الاستكشاف الذكي",
    page_icon="⛏️",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    .main .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2.5rem;
        max-width: 1380px;
    }
    .hero-banner {
        background: linear-gradient(135deg, #151922 0%, #242b3d 60%, #3a2e16 100%);
        border: 1px solid rgba(212, 175, 55, 0.35);
        border-radius: 16px;
        padding: 1.4rem 1.7rem;
        margin-bottom: 1.2rem;
        color: #f8fafc;
    }
    .hero-title {
        font-size: 1.65rem;
        font-weight: 800;
        color: #f3d26b;
        margin: 0 0 0.35rem 0;
    }
    .hero-sub {
        font-size: 0.98rem;
        color: #cbd5e1;
        margin: 0;
        line-height: 1.6;
    }
    div[data-testid="stMetric"] {
        background-color: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(148, 163, 184, 0.22);
        border-radius: 12px;
        padding: 0.75rem 0.9rem;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ==========================================
# نظام الدخول والأمان
# ==========================================
def check_authentication() -> bool:
    app_password = ""
    try:
        app_password = str(st.secrets.get("APP_PASSWORD", ""))
    except Exception:
        app_password = ""

    # إذا لم يتم ضبط كلمة مرور في secrets، نسمح بالدخول مع تنبيه واضح
    if not app_password:
        return True

    if st.session_state.get("authenticated", False):
        return True

    st.markdown(
        """
        <div class="hero-banner">
            <p class="hero-title">⛏️ شركة عبر الجبال للتعدين — بوابة الدخول الآمنة</p>
            <p class="hero-sub">منصة الاستكشاف التعديني بالاستشعار عن بعد وتحليل العروق والأهداف الميدانية</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns([1, 1.4, 1])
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


# ==========================================
# دوال مساعدة للهندسة الجغرافية والقياسات
# ==========================================
def normalize_geometry(geom):
    if geom is None or geom.is_empty:
        return None
    if not geom.is_valid:
        geom = geom.buffer(0)
    if isinstance(geom, Polygon):
        return geom
    if isinstance(geom, MultiPolygon):
        return geom
    if hasattr(geom, "geoms"):
        polys = [g for g in geom.geoms if isinstance(g, (Polygon, MultiPolygon)) and not g.is_empty]
        if polys:
            merged = unary_union(polys)
            if isinstance(merged, (Polygon, MultiPolygon)):
                return merged
    return None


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
            "bounds": (32.95, 23.95, 33.05, 24.05),
        }

    centroid = clean_geom.centroid
    lat_rad = math.radians(centroid.y)
    km_per_deg_lat = 110.574
    km_per_deg_lon = 111.320 * max(math.cos(lat_rad), 0.15)

    minx, miny, maxx, maxy = clean_geom.bounds
    width_km = max((maxx - minx) * km_per_deg_lon, 0.1)
    height_km = max((maxy - miny) * km_per_deg_lat, 0.1)

    # تقدير مساحة ومحيط تقريبي دقيق في نطاق البلوك
    raw_area_deg2 = clean_geom.area
    area_sqkm = round(raw_area_deg2 * km_per_deg_lat * km_per_deg_lon, 3)
    if area_sqkm <= 0:
        area_sqkm = round(width_km * height_km * 0.45, 3)

    area_feddan = round(area_sqkm * 238.095, 2)
    perimeter_km = round(clean_geom.length * ((km_per_deg_lat + km_per_deg_lon) / 2.0), 3)
    if perimeter_km <= 0:
        perimeter_km = round(2.0 * (width_km + height_km), 3)

    return {
        "name": name,
        "geometry": clean_geom,
        "area_sqkm": area_sqkm,
        "area_feddan": area_feddan,
        "perimeter_km": perimeter_km,
        "center_lat": round(float(centroid.y), 6),
        "center_lon": round(float(centroid.x), 6),
        "bounds": (minx, miny, maxx, maxy),
    }


def make_default_sample_blocks() -> list:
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


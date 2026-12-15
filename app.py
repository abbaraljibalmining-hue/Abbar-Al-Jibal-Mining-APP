import io
import os
import json
import math
from datetime import datetime

import streamlit as st
import pandas as pd
import numpy as np
from PIL import Image
import folium
from streamlit_folium import st_folium
from shapely.geometry import Polygon, Point
from pyproj import Geod
from pypdf import PdfReader
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
import arabic_reshaper
from bidi.algorithm import get_display

# استدعاء اختياري لمكتبة الذكاء الاصطناعي ومكتبة Earth Engine
try:
    from google import genai
except ImportError:
    genai = None

try:
    import ee
except ImportError:
    ee = None


# ==========================================
# 1. إعدادات الصفحة والهوية البصرية
# ==========================================
COMPANY_NAME = "شركة عبر الجبال للتعدين وسبك ودمغ الذهب"
HQ_LOCATION = "مركز نصر النوبة - محافظة أسوان"
LOGO_FILE = "SAVE_٢٢١٣٣٩_٢٠٢٦٠٣١٨.jpg"

st.set_page_config(
    page_title=f"{COMPANY_NAME} | منظومة التعدين والبيانات الجغرافية",
    page_icon="⛏️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# تنسيق عربي RTL وألوان داكنة وذهبية تليق بهوية الشركة
st.markdown(
    """
    <style>
        .stApp {
            direction: RTL;
            text-align: right;
        }
        .main-header {
            background: linear-gradient(135deg, #0b192c 0%, #162d4d 65%, #243b55 100%);
            border: 1px solid #d4af37;
            border-radius: 14px;
            padding: 18px 24px;
            margin-bottom: 18px;
            color: #ffffff;
        }
        .main-header h1 {
            color: #f5d061;
            margin: 0 0 6px 0;
            font-size: 1.65rem;
        }
        .main-header p {
            margin: 0;
            color: #e2e8f0;
            font-size: 0.98rem;
        }
        .metric-card {
            background-color: #111c2d;
            border: 1px solid rgba(212, 175, 55, 0.35);
            border-radius: 10px;
            padding: 14px;
            text-align: center;
        }
        div[data-testid="stDataFrame"] {
            direction: RTL;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==========================================
# 2. دوال مساعدة (عربي، مساحة، PDF، EE، Gemini)
# ==========================================
def ar_text(text: str) -> str:
    """ضبط النص العربي للعرض الصحيح داخل ملفات PDF و Matplotlib."""
    if not text:
        return ""
    reshaped = arabic_reshaper.reshape(str(text))
    return get_display(reshaped)


def calc_polygon_area_km2(coords_latlon: list[tuple[float, float]]) -> float:
    """حساب مساحة مضلع بالكم مربع باستخدام WGS84."""
    if len(coords_latlon) < 3:
        return 0.0
    geod = Geod(ellps="WGS84")
    lons = [pt[1] for pt in coords_latlon]
    lats = [pt[0] for pt in coords_latlon]
    area_m2, _ = geod.polygon_area_plugin(lons, lats)
    return abs(area_m2) / 1_000_000.0


def init_gee(project_id: str | None = None) -> tuple[bool, str]:
    """تهيئة Google Earth Engine بشكل آمن."""
    if ee is None:
        return False, "مكتبة earthengine-api غير مثبتة في البيئة الحالية."
    try:
        if project_id:
            ee.Initialize(project=project_id)
        else:
            ee.Initialize()
        return True, "تم الاتصال بـ Google Earth Engine بنجاح."
    except Exception as e:
        return False, f"تعذر الاتصال بـ Earth Engine حالياً: {e}"


def ask_gemini(prompt: str, api_key: str | None = None) -> str:
    """إرسال استعلام تحليلي إلى Gemini باستخدام google-genai."""
    key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if genai is None:
        return "مكتبة google-genai غير متوفرة في البيئة."
    if not key:
        return "يرجى إدخال مفتاح Gemini API من القائمة الجانبية لتفعيل التحليل الذكي."
    try:
        client = genai.Client(api_key=key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        return response.text or "لم يتم إرجاع نص من النموذج."
    except Exception as e:
        return f"حدث خطأ أثناء الاتصال بالنموذج: {e}"


def extract_pdf_text(uploaded_file) -> str:
    """استخراج النصوص من ملف PDF مرفوع."""
    try:
        reader = PdfReader(uploaded_file)
        pages_text = []
        for idx, page in enumerate(reader.pages, start=1):
            txt = page.extract_text() or ""
            if txt.strip():
                pages_text.append(f"--- صفحة {idx} ---\n{txt.strip()}")
        return "\n\n".join(pages_text) if pages_text else "لم يتم العثور على نص قابل للقراءة في ملف PDF."
    except Exception as e:
        return f"تعذر قراءة ملف PDF: {e}"


def generate_pdf_report(
    title: str,
    sector_name: str,
    notes: str,
    df_blocks: pd.DataFrame,
    logo_path: str = LOGO_FILE,
) -> bytes:
    """إنشاء تقرير PDF منسق باللغة العربية."""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    # محاولة إيجاد خط عربي متاح على النظام
    font_candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:\\Windows\\Fonts\\arial.ttf",
        "C:\\Windows\\Fonts\\tahoma.ttf",
    ]
    font_name = "Helvetica"
    for fpath in font_candidates:
        if os.path.exists(fpath):
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont

            pdfmetrics.registerFont(TTFont("ArabicFont", fpath))
            font_name = "ArabicFont"
            break

    c.setFont(font_name, 15)
    c.drawRightString(width - 40, height - 45, ar_text(COMPANY_NAME))

    c.setFont(font_name, 11)
    c.drawRightString(width - 40, height - 65, ar_text(f"المقر: {HQ_LOCATION} | التاريخ: {datetime.now().strftime('%Y-%m-%d')}"))

    if os.path.exists(logo_path):
        try:
            img = ImageReader(logo_path)
            c.drawImage(img, 40, height - 85, width=65, height=55, preserveAspectRatio=True, mask="auto")
        except Exception:
            pass

    c.line(40, height - 95, width - 40, height - 95)

    y = height - 125
    c.setFont(font_name, 13)
    c.drawRightString(width - 40, y, ar_text(f"عنوان التقرير: {title}"))
    y -= 22

    c.setFont(font_name, 11)
    c.drawRightString(width - 40, y, ar_text(f"القطاع / المنطقة: {sector_name}"))
    y -= 28

    c.drawRightString(width - 40, y, ar_text("ملخص المربعات والنقاط المسجلة:"))
    y -= 20

    c.setFont(font_name, 10)
    if not df_blocks.empty:
        for _, row in df_blocks.head(18).iterrows():
            line = (
                f"{row.get('اسم المربع / النقطة', '')} | "
                f"خط العرض: {row.get('خط العرض (Lat)', '')} | "
                f"خط الطول: {row.get('خط الطول (Lon)', '')} | "
                f"الحالة: {row.get('الحالة', '')}"
            )
            c.drawRightString(width - 40, y, ar_text(line))
            y -= 16
            if y < 110:
                c.showPage()
                y = height - 50
                c.setFont(font_name, 10)
    else:
        c.drawRightString(width - 40, y, ar_text("لا توجد بيانات مربعات مسجلة حالياً."))
        y -= 18

    y -= 10
    c.setFont(font_name, 11)
    c.drawRightString(width - 40, y, ar_text("ملاحظات فنية وإدارية:"))
    y -= 18
    c.setFont(font_name, 10)
    for paragraph in (notes or "لا توجد ملاحظات إضافية.").splitlines():
        c.drawRightString(width - 40, y, ar_text(paragraph[:110]))
        y -= 15
        if y < 50:
            c.showPage()
            y = height - 50
            c.setFont(font_name, 10)

    c.save()
    buffer.seek(0)
    return buffer.getvalue()


# ==========================================
# 3. تهيئة البيانات الافتراضية في الجلسة
# ==========================================
if "blocks_df" not in st.session_state:
    st.session_state.blocks_df = pd.DataFrame(
        [
            {
                "اسم المربع / النقطة": "نقطة تمركز نصر النوبة",
                "خط العرض (Lat)": 23.9700,
                "خط الطول (Lon)": 32.8700,
                "القطاع": "مركز نصر النوبة - أسوان",
                "الحالة": "موقع إداري / لوجستي",
            },
            {
                "اسم المربع / النقطة": "قطاع استكشاف شرق النيل 01",
                "خط العرض (Lat)": 24.2500,
                "خط الطول (Lon)": 33.4500,
                "القطاع": "الصحراء الشرقية",
                "الحالة": "قيد الدراسة الجيولوجية",
            },
        ]
    )

if "ai_history" not in st.session_state:
    st.session_state.ai_history = []


# ==========================================
# 4. القائمة الجانبية (الإعدادات والملفات)
# ==========================================
with st.sidebar:
    if os.path.exists(LOGO_FILE):
        try:
            st.image(Image.open(LOGO_FILE), caption=COMPANY_NAME, use_container_width=True)
        except Exception:
            pass

    st.markdown(f"### {COMPANY_NAME}")
    st.caption(HQ_LOCATION)
    st.divider()

    gemini_key_input = st.text_input(
        "مفتاح Gemini API (اختياري)",
        type="password",
        help="يمكن أيضاً ضبطه عبر متغير البيئة GEMINI_API_KEY",
    )

    gee_project_input = st.text_input(
        "معرّف مشروع Google Earth Engine (اختياري)",
        placeholder="مثال: my-gee-project",
    )
    if st.button("اختبار اتصال Earth Engine", use_container_width=True):
        ok, msg = init_gee(gee_project_input.strip() or None)
        if ok:
            st.success(msg)
        else:
            st.warning(msg)

    st.divider()
    st.markdown("### إضافة مربع أو نقطة جديدة")
    with st.form("add_block_form", clear_on_submit=True):
        b_name = st.text_input("اسم المربع أو النقطة")
        b_lat = st.number_input("خط العرض (Lat)", value=24.0000, format="%.6f")
        b_lon = st.number_input("خط الطول (Lon)", value=33.0000, format="%.6f")
        b_sector = st.text_input("القطاع", value="مركز نصر النوبة - أسوان")
        b_status = st.selectbox(
            "الحالة",
            ["قيد الدراسة الجيولوجية", "موقع استخراج / معالجة", "موقع إداري / لوجستي", "متابعة ميدانية"],
        )
        submitted = st.form_submit_button("إضافة للجدول والخريطة", use_container_width=True)
        if submitted and b_name.strip():
            new_row = pd.DataFrame(
                [
                    {
                        "اسم المربع / النقطة": b_name.strip(),
                        "خط العرض (Lat)": float(b_lat),
                        "خط الطول (Lon)": float(b_lon),
                        "القطاع": b_sector.strip() or HQ_LOCATION,
                        "الحالة": b_status,
                    }
                ]
            )
            st.session_state.blocks_df = pd.concat([st.session_state.blocks_df, new_row], ignore_index=True)
            st.success("تمت إضافة النقطة/المربع بنجاح.")


# ==========================================
# 5. الترويسة الرئيسية والمؤشرات
# ==========================================
st.markdown(
    f"""
    <div class="main-header">
        <h1>{COMPANY_NAME}</h1>
        <p>منظومة متابعة المواقع والمربعات التعدينية والتحليل الجغرافي والتقارير — {HQ_LOCATION}</p>
    </div>
    """,
    unsafe_allow_html=True,
)

df_current = st.session_state.blocks_df.copy()
total_points = len(df_current)
active_study = int((df_current["الحالة"] == "قيد الدراسة الجيولوجية").sum()) if not df_current.empty else 0

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.metric("إجمالي النقاط / المربعات المسجلة", total_points)
with c2:
    st.metric("مواقع قيد الدراسة الجيولوجية", active_study)
with c3:
    st.metric("المقر الرئيسي", "مركز نصر النوبة")
with c4:
    st.metric("تاريخ التشغيل", datetime.now().strftime("%Y-%m-%d"))


# ==========================================
# 6. التبويبات الرئيسية للتطبيق
# ==========================================
tab_map, tab_data, tab_docs, tab_ai = st.tabs(
    [
        "🗺️ الخريطة والبيانات الجغرافية",
        "📊 جدول المربعات وحساب المساحات",
        "📄 قراءة PDF وتصدير التقرير",
        "🤖 المساعد التحليلي (Gemini)",
    ]
)

# --- تبويب الخريطة ---
with tab_map:
    st.subheader("الخريطة التفاعلية للمواقع والمربعات")
    if not df_current.empty:
        center_lat = float(df_current["خط العرض (Lat)"].mean())
        center_lon = float(df_current["خط الطول (Lon)"].mean())
    else:
        center_lat, center_lon = 23.9700, 32.8700

    m = folium.Map(location=[center_lat, center_lon], zoom_start=7, control_scale=True)

    # إضافة طبقات خرائط إضافية
    folium.TileLayer("OpenStreetMap", name="خريطة الشوارع").add_to(m)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri",
        name="صور أقمار صناعية (Esri)",
    ).add_to(m)

    coords_for_poly = []
    for _, row in df_current.iterrows():
        lat = float(row["خط العرض (Lat)"])
        lon = float(row["خط الطول (Lon)"])
        coords_for_poly.append((lat, lon))
        popup_html = (
            f"<b>{row['اسم المربع / النقطة']}</b><br>"
            f"القطاع: {row['القطاع']}<br>"
            f"الحالة: {row['الحالة']}<br>"
            f"الإحداثيات: {lat:.5f}, {lon:.5f}"
        )
        folium.Marker(
            location=[lat, lon],
            popup=folium.Popup(popup_html, max_width=280),
            tooltip=row["اسم المربع / النقطة"],
            icon=folium.Icon(color="darkblue", icon="map-marker"),
        ).add_to(m)

    if len(coords_for_poly) >= 3:
        folium.Polygon(
            locations=coords_for_poly,
            color="#d4af37",
            weight=2,
            fill=True,
            fill_color="#d4af37",
            fill_opacity=0.18,
            tooltip="مضلع يربط النقاط المسجلة",
        ).add_to(m)

    folium.LayerControl().add_to(m)
    st_folium(m, width="100%", height=500, returned_objects=[])

# --- تبويب الجدول وحساب المساحات ---
with tab_data:
    st.subheader("جدول المربعات والنقاط المسجلة")
    edited_df = st.data_editor(
        st.session_state.blocks_df,
        num_rows="dynamic",
        use_container_width=True,
        key="blocks_editor",
    )
    st.session_state.blocks_df = edited_df

    st.markdown("#### حساب مساحة المضلع الناتج عن ترتيب النقاط الحالية")
    poly_pts = [
        (float(r["خط العرض (Lat)"]), float(r["خط الطول (Lon)"]))
        for _, r in edited_df.iterrows()
        if pd.notna(r["خط العرض (Lat)"]) and pd.notna(r["خط الطول (Lon)"])
    ]
    if len(poly_pts) >= 3:
        area_km2 = calc_polygon_area_km2(poly_pts)
        st.info(f"المساحة التقريبية للمضلع الواصل بين النقاط المسجلة: **{area_km2:,.3f} كم²**")
    else:
        st.caption("أضف 3 نقاط أو أكثر لحساب المساحة التقريبية للمضلع.")

    # تصدير CSV
    csv_bytes = edited_df.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="⬇️ تحميل البيانات بصيغة CSV",
        data=csv_bytes,
        file_name="abbar_al_jibal_blocks.csv",
        mime="text/csv",
    )

# --- تبويب قراءة PDF وتصدير التقرير ---
with tab_docs:
    st.subheader("قراءة ملفات PDF وتوليد تقرير PDF")
    col_left, col_right = st.columns(2)

    with col_left:
        st.markdown("#### استخراج نص من ملف PDF")
        pdf_file = st.file_uploader("ارفع ملف PDF (تقارير، تراخيص، دراسات)", type=["pdf"])
        if pdf_file is not None:
            extracted_txt = extract_pdf_text(pdf_file)
            st.text_area("النص المستخرج", value=extracted_txt, height=260)

    with col_right:
        st.markdown("#### إنشاء تقرير PDF جديد")
        rep_title = st.text_input("عنوان التقرير", value="تقرير متابعة المواقع والمربعات التعدينية")
        rep_sector = st.text_input("نطاق التقرير", value=HQ_LOCATION)
        rep_notes = st.text_area(
            "ملاحظات التقرير",
            value="إعداد بيانات المواقع والنقاط المسجلة وتحديث سجل المتابعة.",
            height=130,
        )
        if st.button("توليد ملف PDF", type="primary", use_container_width=True):
            pdf_bytes = generate_pdf_report(
                title=rep_title,
                sector_name=rep_sector,
                notes=rep_notes,
                df_blocks=st.session_state.blocks_df,
                logo_path=LOGO_FILE,
            )
            st.download_button(
                label="⬇️ تنزيل تقرير PDF",
                data=pdf_bytes,
                file_name=f"abbar_report_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

# --- تبويب المساعد التحليلي ---
with tab_ai:
    st.subheader("المساعد التحليلي الفني والإداري")
    st.caption("يمكنك طرح أسئلة تتعلق بتنظيم البيانات الجغرافية، صياغة الخطابات، أو مراجعة خطط العمل.")

    user_prompt = st.text_area("اكتب سؤالك أو طلبك هنا:", height=110)
    if st.button("إرسال للتحليل", type="primary"):
        if user_prompt.strip():
            context_summary = (
                f"الشركة: {COMPANY_NAME}، المقر: {HQ_LOCATION}، "
                f"عدد النقاط المسجلة حالياً: {len(st.session_state.blocks_df)}.\n"
                f"المطلوب: {user_prompt.strip()}"
            )
            with st.spinner("جاري التحليل..."):
                reply = ask_gemini(context_summary, api_key=gemini_key_input.strip() or None)
            st.session_state.ai_history.append((user_prompt.strip(), reply))

    for q, a in reversed(st.session_state.ai_history):
        st.markdown(f"**السؤال:** {q}")
        st.markdown(a)
        st.divider()

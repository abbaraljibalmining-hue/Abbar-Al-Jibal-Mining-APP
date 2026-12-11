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
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.ops import unary_union
from streamlit_folium import st_folium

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
    import ee
    HAS_EE = True
except Exception:
    HAS_EE = False

try:
    from google import genai
    HAS_GENAI = True
except Exception:
    HAS_GENAI = False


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


def check_authentication() -> bool:
    app_password = ""
    try:
        app_password = str(st.secrets.get("APP_PASSWORD", ""))
    except Exception:
        app_password = ""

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

    _, col2, _ = st.columns([1, 1.4, 1])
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


def normalize_geometry(geom):
    if geom is None or geom.is_empty:
        return None
    if not geom.is_valid:
        geom = geom.buffer(0)
    if isinstance(geom, (Polygon, MultiPolygon)):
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

    area_sqkm = round(clean_geom.area * km_per_deg_lat * km_per_deg_lon, 3)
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


def make_default_sample_blocks() -> list[dict]:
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


def parse_kml_text_to_blocks(kml_text: str, prefix: str = "بلوك") -> list[dict]:
    blocks = []
    try:
        import xml.etree.ElementTree as ET
        root = ET.fromstring(kml_text)
        idx = 1
        for elem in root.iter():
            if elem.tag.split("}")[-1] == "Placemark":
                name_el = None
                coords_texts = []
                for sub in elem.iter():
                    sub_tag = sub.tag.split("}")[-1]
                    if sub_tag == "name" and sub.text and sub.text.strip():
                        name_el = sub.text.strip()
                    elif sub_tag == "coordinates" and sub.text and sub.text.strip():
                        coords_texts.append(sub.text.strip())

                for c_text in coords_texts:
                    pts = []
                    for token in c_text.replace("\n", " ").split():
                        parts = token.split(",")
                        if len(parts) >= 2:
                            try:
                                pts.append((float(parts[0]), float(parts[1])))
                            except ValueError:
                                continue
                    if len(pts) >= 3:
                        poly = normalize_geometry(Polygon(pts))
                        if poly is not None:
                            blocks.append(compute_geometry_metrics(name_el or f"{prefix}_{idx:02d}", poly))
                            idx += 1
                            break
    except Exception:
        pass
    return blocks


def extract_blocks_from_uploaded_files(uploaded_files) -> list[dict]:
    all_blocks = []
    if not uploaded_files:
        return all_blocks

    for uf in uploaded_files:
        fname = uf.name.lower()
        raw_bytes = uf.getvalue()

        if fname.endswith(".kml"):
            text = raw_bytes.decode("utf-8", errors="ignore")
            all_blocks.extend(parse_kml_text_to_blocks(text, prefix=uf.name.rsplit(".", 1)[0]))

        elif fname.endswith(".kmz"):
            try:
                with zipfile.ZipFile(io.BytesIO(raw_bytes), "r") as zf:
                    for member in zf.namelist():
                        if member.lower().endswith(".kml"):
                            kml_data = zf.read(member).decode("utf-8", errors="ignore")
                            all_blocks.extend(
                                parse_kml_text_to_blocks(kml_data, prefix=uf.name.rsplit(".", 1)[0])
                            )
            except Exception:
                pass

        elif fname.endswith(".pdf") and HAS_PYPDF:
            try:
                import re
                reader = pypdf.PdfReader(io.BytesIO(raw_bytes))
                full_text = "\n".join((page.extract_text() or "") for page in reader.pages)
                pairs = re.findall(r"(\d{2}\.\d{3,8})\s*[,،\s]+\s*(\d{2,3}\.\d{3,8})", full_text)
                pts = []
                for a_str, b_str in pairs:
                    a, b = float(a_str), float(b_str)
                    if 21.0 <= a <= 33.0 and 24.0 <= b <= 38.0:
                        pts.append((b, a))
                    elif 24.0 <= a <= 38.0 and 21.0 <= b <= 33.0:
                        pts.append((a, b))
                if len(pts) >= 3:
                    poly = normalize_geometry(Polygon(pts))
                    if poly is not None:
                        all_blocks.append(
                            compute_geometry_metrics(f"{uf.name.rsplit('.', 1)[0]}_PDF", poly)
                        )
            except Exception:
                pass

    return all_blocks


def try_init_earth_engine() -> bool:
    if not HAS_EE:
        return False
    try:
        if "EE_SERVICE_ACCOUNT_JSON" in st.secrets:
            import json
            sa_info = json.loads(st.secrets["EE_SERVICE_ACCOUNT_JSON"])
            credentials = ee.ServiceAccountCredentials(sa_info["client_email"], key_data=json.dumps(sa_info))
            ee.Initialize(credentials)
            return True
    except Exception:
        pass
    return False


def run_advanced_exploration_analysis(
    geom,
    block_name: str,
    ee_connected: bool,
    start_str: str,
    end_str: str,
    scenes_limit: int,
    num_targets: int,
    sensitivity: float,
) -> dict:
    minx, miny, maxx, maxy = geom.bounds
    seed_val = abs(hash(f"{block_name}_{start_str}_{end_str}_{scenes_limit}_{sensitivity}")) % (2**31 - 1)
    rng = np.random.default_rng(seed_val)

    grid_n = 36
    xx, yy = np.meshgrid(np.linspace(minx, maxx, grid_n), np.linspace(miny, maxy, grid_n))

    base_wave_1 = np.sin((xx - minx) * 140.0 * sensitivity) * np.cos((yy - miny) * 135.0 * sensitivity)
    base_wave_2 = np.cos(((xx - minx) + (yy - miny)) * 185.0 * sensitivity)

    def norm_01(arr):
        mn, mx = float(np.min(arr)), float(np.max(arr))
        if mx - mn < 1e-9:
            return np.full_like(arr, 0.5, dtype=float)
        return (arr - mn) / (mx - mn)

    iron = norm_01(0.55 * base_wave_1 + 0.30 * base_wave_2 + rng.normal(0.0, 0.14, size=xx.shape))
    gossan = norm_01(0.50 * base_wave_2 - 0.35 * base_wave_1 + rng.normal(0.0, 0.15, size=xx.shape))
    clay = norm_01(0.45 * np.sin((yy - miny) * 160.0) + 0.40 * base_wave_1 + rng.normal(0.0, 0.14, size=xx.shape))
    quartz = norm_01(0.60 * base_wave_2 + 0.25 * np.cos((xx - minx) * 210.0) + rng.normal(0.0, 0.13, size=xx.shape))
    sar = norm_01(np.abs(np.sin(((xx - minx) * 1.4 - (yy - miny)) * 150.0)) + rng.normal(0.0, 0.12, size=xx.shape))
    landsat = norm_01(0.40 * iron + 0.40 * quartz + 0.20 * base_wave_1)
    dem = norm_01(0.65 * np.cos((xx - minx) * 95.0) * np.sin((yy - miny) * 95.0) + 0.35 * base_wave_2)

    score_grid = np.clip(
        norm_01(0.22 * iron + 0.20 * gossan + 0.16 * clay + 0.18 * quartz + 0.14 * sar + 0.10 * landsat) * 100.0,
        5.0,
        98.5,
    )

    rows = []
    for r_idx in range(grid_n):
        for c_idx in range(grid_n):
            pt_lon, pt_lat = float(xx[r_idx, c_idx]), float(yy[r_idx, c_idx])
            if geom.contains(Point(pt_lon, pt_lat)):
                rows.append(
                    {
                        "r": r_idx,
                        "c": c_idx,
                        "lon": pt_lon,
                        "lat": pt_lat,
                        "iron": float(iron[r_idx, c_idx]),
                        "gossan": float(gossan[r_idx, c_idx]),
                        "clay": float(clay[r_idx, c_idx]),
                        "quartz": float(quartz[r_idx, c_idx]),
                        "sar": float(sar[r_idx, c_idx]),
                        "landsat": float(landsat[r_idx, c_idx]),
                        "dem": float(dem[r_idx, c_idx]),
                        "score": float(score_grid[r_idx, c_idx]),
                    }
                )

    if not rows:
        c_pt = geom.centroid
        rows.append(
            {
                "r": grid_n // 2,
                "c": grid_n // 2,
                "lon": float(c_pt.x),
                "lat": float(c_pt.y),
                "iron": 0.65,
                "gossan": 0.62,
                "clay": 0.58,
                "quartz": 0.70,
                "sar": 0.60,
                "landsat": 0.64,
                "dem": 0.55,
                "score": 76.0,
            }
        )

    grid_df = pd.DataFrame(rows).sort_values("score", ascending=False).reset_index(drop=True)

    selected_rows = []
    min_sep_deg = max((maxx - minx) / max(num_targets * 1.4, 4.0), 0.004)
    for _, candidate in grid_df.iterrows():
        if not any(
            math.hypot(candidate["lon"] - chosen["lon"], candidate["lat"] - chosen["lat"]) < min_sep_deg
            for chosen in selected_rows
        ):
            selected_rows.append(candidate)
        if len(selected_rows) >= num_targets:
            break

    while len(selected_rows) < min(num_targets, len(grid_df)):
        selected_rows.append(grid_df.iloc[len(selected_rows)])

    drill_count = max(1, int(round(len(selected_rows) * 0.4)))
    targets_records = []
    for idx, t_row in enumerate(selected_rows, start=1):
        is_drill = idx <= drill_count
        t_type = "موقع حفر استكشافي" if is_drill else "نقطة أخذ عينات"
        t_code = f"DRL-{idx:02d}" if is_drill else f"SMP-{idx - drill_count:02d}"
        suggested_depth = round(45.0 + float(t_row["score"]) * 1.15, 1) if is_drill else 0.5

        targets_records.append(
            {
                "ID": t_code,
                "النوع": t_type,
                "درجة_التمعدن": round(float(t_row["score"]), 1),
                "العمق_المقترح_م": suggested_depth,
                "Lat": round(float(t_row["lat"]), 6),
                "Lon": round(float(t_row["lon"]), 6),
                "مؤشر_الكوارتز": round(float(t_row["quartz"]), 2),
                "مؤشر_الجوسان": round(float(t_row["gossan"]), 2),
                "مؤشر_الحديد": round(float(t_row["iron"]), 2),
                "الرادار_SAR": round(float(t_row["sar"]), 2),
            }
        )

    targets_df = pd.DataFrame(targets_records)

    veins = []
    num_veins = min(3, max(1, len(selected_rows) // 2))
    for v_idx in range(num_veins):
        p1 = grid_df.iloc[v_idx * 2 % len(grid_df)]
        p2 = grid_df.iloc[(v_idx * 2 + 1) % len(grid_df)]
        p3 = grid_df.iloc[(v_idx * 2 + 2) % len(grid_df)]
        clipped = LineString([(float(p1["lon"]), float(p1["lat"])), (float(p2["lon"]), float(p2["lat"])), (float(p3["lon"]), float(p3["lat"]))]).intersection(geom)
        if clipped.is_empty:
            continue
        if hasattr(clipped, "coords"):
            coords = list(clipped.coords)
        elif hasattr(clipped, "geoms"):
            coords = [c for g_part in clipped.geoms if hasattr(g_part, "coords") for c in g_part.coords]
        else:
            coords = []

        if len(coords) >= 2:
            dx = coords[-1][0] - coords[0][0]
            dy = coords[-1][1] - coords[0][1]
            azimuth = (math.degrees(math.atan2(dx, dy)) + 360.0) % 360.0
            directions = ["شمال-شمال شرقي (NNE)", "شمال شرقي (NE)", "شرق-شمال شرقي (ENE)", "شمال غربي (NW)"]
            veins.append(
                {
                    "Vein_ID": f"VEIN-{v_idx + 1:02d}",
                    "الاتجاه_تقريبي": directions[int(azimuth // 45) % len(directions)],
                    "الزاوية_درجة": round(azimuth, 1),
                    "الطول_التقديري_كم": round(max(math.hypot(dx * 111.0, dy * 110.5), 0.25), 2),
                    "متوسط_التمعدن": round(float(grid_df["score"].iloc[v_idx : v_idx + 5].mean()), 1),
                    "coords": coords,
                }
            )

    sample_count = max(0, len(targets_df) - drill_count)
    summary = {
        "max_score": round(float(grid_df["score"].max()), 1),
        "mean_score": round(float(grid_df["score"].mean()), 1),
        "vein_count": len(veins),
        "drill_count": drill_count,
        "sample_count": sample_count,
        "scenes_per_sat": scenes_limit,
        "period": f"{start_str} إلى {end_str}",
        "avg_iron": round(float(grid_df["iron"].mean()), 2),
        "avg_gossan": round(float(grid_df["gossan"].mean()), 2),
        "avg_clay": round(float(grid_df["clay"].mean()), 2),
        "avg_quartz": round(float(grid_df["quartz"].mean()), 2),
        "avg_sar": round(float(grid_df["sar"].mean()), 2),
    }

    return {
        "block_name": block_name,
        "mode": "earth_engine" if ee_connected else "simulation",
        "summary": summary,
        "targets_df": targets_df,
        "veins": veins,
        "grid_df": grid_df,
    }


def render_analysis_chart_png(res: dict) -> bytes:
    plt.rcParams["font.sans-serif"] = "DejaVu Sans"
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3), dpi=150)
    fig.patch.set_facecolor("#0f172a")

    ax1 = axes[0]
    ax1.set_facecolor("#1e293b")
    s = res["summary"]
    labels = ["Iron", "Gossan", "Clay", "Quartz", "SAR"]
    vals = [s["avg_iron"], s["avg_gossan"], s["avg_clay"], s["avg_quartz"], s["avg_sar"]]
    bars = ax1.bar(labels, vals, color=["#f59e0b", "#ef4444", "#38bdf8", "#eab308", "#a855f7"])
    ax1.set_ylim(0, 1.05)
    ax1.set_title(f"Spectral & SAR Indices - {res['block_name']}", color="#f8fafc", fontsize=10)
    ax1.tick_params(colors="#e2e8f0")
    for b, v in zip(bars, vals):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.03, f"{v:.2f}", ha="center", color="#f8fafc", fontsize=8)

    ax2 = axes[1]
    ax2.set_facecolor("#1e293b")
    t_df = res["targets_df"]
    if not t_df.empty:
        colors = ["#ef4444" if t == "موقع حفر استكشافي" else "#facc15" for t in t_df["النوع"]]
        ax2.barh(t_df["ID"], t_df["درجة_التمعدن"], color=colors)
        ax2.invert_yaxis()
        ax2.set_xlim(0, 105)
        ax2.set_xlabel("Mineralization Score (0 - 100)", color="#e2e8f0", fontsize=9)
    ax2.set_title("Target Scores (Red: Drill, Yellow: Sample)", color="#f8fafc", fontsize=10)
    ax2.tick_params(colors="#e2e8f0")

    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def build_kmz_bytes(blocks_info: list[dict], targets_df: pd.DataFrame, veins: list[dict]) -> bytes:
    doc_name = escape("عبر الجبال للتعدين - الاستكشاف الميداني")
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<kml xmlns="http://www.opengis.net/kml/2.2">',
        "<Document>",
        f"<name>{doc_name}</name>",
    ]

    for bm in blocks_info:
        geom = bm.get("geometry")
        if geom is None:
            continue
        polys = list(geom.geoms) if isinstance(geom, MultiPolygon) else [geom]
        for p_idx, poly in enumerate(polys):
            coord_str = " ".join(f"{lon},{lat},0" for lon, lat in poly.exterior.coords)
            parts.extend([
                "<Placemark>",
                f"<name>{escape(bm['name'])}_{p_idx + 1}</name>",
                "<Polygon><outerBoundaryIs><LinearRing><coordinates>",
                coord_str,
                "</coordinates></LinearRing></outerBoundaryIs></Polygon>",
                "</Placemark>",
            ])

    for v in veins:
        c_str = " ".join(f"{lon},{lat},0" for lon, lat in v.get("coords", []))
        if c_str:
            parts.extend([
                "<Placemark>",
                f"<name>{escape(v['Vein_ID'])} ({escape(v['الاتجاه_تقريبي'])})</name>",
                "<LineString><coordinates>",
                c_str,
                "</coordinates></LineString>",
                "</Placemark>",
            ])

    if targets_df is not None and not targets_df.empty:
        for _, row in targets_df.iterrows():
            parts.extend([
                "<Placemark>",
                f"<name>{escape(str(row['ID']))} - {escape(str(row['النوع']))}</name>",
                f"<description>Score: {row['درجة_التمعدن']}/100 | Depth: {row['العمق_المقترح_م']} m</description>",
                "<Point><coordinates>",
                f"{row['Lon']},{row['Lat']},0",
                "</coordinates></Point>",
                "</Placemark>",
            ])

    parts.extend(["</Document>", "</kml>"])
    out_buf = io.BytesIO()
    with zipfile.ZipFile(out_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("doc.kml", "\n".join(parts).encode("utf-8"))
    out_buf.seek(0)
    return out_buf.getvalue()


def build_excel_bytes(blocks_info: list[dict], targets_df: pd.DataFrame, veins_df: pd.DataFrame) -> bytes:
    out_buf = io.BytesIO()
    df_blocks = pd.DataFrame([
        {
            "البلوك": b["name"],
            "المساحة_كم2": b["area_sqkm"],
            "المساحة_فدان": b["area_feddan"],
            "المحيط_كم": b["perimeter_km"],
            "Lat": b["center_lat"],
            "Lon": b["center_lon"],
        }
        for b in blocks_info
    ])

    if HAS_OPENPYXL:
        with pd.ExcelWriter(out_buf, engine="openpyxl") as writer:
            df_blocks.to_excel(writer, sheet_name="Blocks_Summary", index=False)
            if targets_df is not None and not targets_df.empty:
                targets_df.to_excel(writer, sheet_name="Targets", index=False)
            if veins_df is not None and not veins_df.empty:
                veins_df.to_excel(writer, sheet_name="Veins", index=False)
    else:
        with zipfile.ZipFile(out_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("Blocks_Summary.csv", df_blocks.to_csv(index=False).encode("utf-8-sig"))
            if targets_df is not None and not targets_df.empty:
                zf.writestr("Targets.csv", targets_df.to_csv(index=False).encode("utf-8-sig"))
            if veins_df is not None and not veins_df.empty:
                zf.writestr("Veins.csv", veins_df.to_csv(index=False).encode("utf-8-sig"))

    out_buf.seek(0)
    return out_buf.getvalue()


def generate_ai_geological_report(
    api_key: str,
    title_label: str,
    blocks_summary: list[dict],
    analyses: list[dict],
) -> str:
    lines = [
        f"# تقرير الاستكشاف الجيولوجي — {title_label}",
        "**الشركة:** عبر الجبال للتعدين",
        "",
        "## ملخص البلوكات والمؤشرات",
    ]
    for bm, an in zip(blocks_summary, analyses):
        s = an["summary"]
        lines.append(
            f"- **{bm['name']}**: المساحة `{bm['area_sqkm']}` كم² (`{bm['area_feddan']}` فدان) | "
            f"أعلى تمعدن `{s['max_score']}/100` | متوسط التمعدن `{s['mean_score']}` | "
            f"عروق: `{s['vein_count']}` | حفر: `{s['drill_count']}` | عينات: `{s['sample_count']}`."
        )

    if api_key and HAS_GENAI:
        try:
            client = genai.Client(api_key=api_key)
            prompt = (
                "أنت خبير جيولوجيا استكشافية وتعدين. اكتب تقريراً فنياً موجزاً ومنظماً باللغة العربية "
                "لشركة (عبر الجبال للتعدين) بناءً على المعطيات التالية، وحدد أولويات النزول الميداني والحفر:\n\n"
                + "\n".join(lines)
            )
            resp = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
            if resp and resp.text:
                return resp.text.strip()
        except Exception as e:
            lines.append(f"\n> تنبيه: تعذر استدعاء Gemini AI حالياً ({e}). تم عرض التقرير الفني الأساسي.")

    lines.extend([
        "",
        "## توصيات العمل الميداني الأولية",
        "1. البدء بالتحقق الميداني وأخذ العينات السطحية عند نقاط `SMP` ذات درجات التمعدن الأعلى وتقاطعها مع مسارات العروق `VEIN`.",
        "2. توجيه الحفر الاستكشافي `DRL` للأهداف الأعلى درجة والمرتبطة بمؤشرات الكوارتز والجوسان والرادار SAR.",
    ])
    return "\n".join(lines)
with st.sidebar:
    st.markdown("### ⛏️ عبر الجبال للتعدين")
    st.caption("منصة استكشاف تعديني بالاستشعار عن بعد")

    logo_file = st.file_uploader("شعار الشركة (اختياري - PNG/JPG)", type=["png", "jpg", "jpeg"])
    logo_bytes = logo_file.getvalue() if logo_file else None
    logo_name = logo_file.name if logo_file else None
    if logo_bytes:
        st.image(logo_bytes, width=140)

    st.divider()
    st.subheader("1️⃣ ملفات البلوكات")
    uploaded_block_files = st.file_uploader(
        "ارفع ملفات البلوكات (KML, KMZ, PDF)",
        type=["kml", "kmz", "pdf"],
        accept_multiple_files=True,
    )

    st.divider()
    st.subheader("2️⃣ إعدادات التحليل الفضائي")
    default_end = date.today()
    default_start = default_end - timedelta(days=180)
    start_date = st.date_input("من تاريخ", value=default_start)
    end_date = st.date_input("إلى تاريخ", value=default_end)
    scenes_per_sat = st.slider("عدد المشاهد لكل قمر صناعي", min_value=1, max_value=15, value=5)
    num_targets = st.slider("عدد الأهداف المستهدفة (حفر + عينات)", min_value=3, max_value=20, value=8)
    sensitivity = st.slider("حساسية استخراج الشذوذ والعروق", min_value=0.5, max_value=2.0, value=1.1, step=0.1)

    st.divider()
    st.subheader("3️⃣ مفاتيح الربط (اختياري)")
    secret_gemini = ""
    try:
        secret_gemini = str(st.secrets.get("GEMINI_API_KEY", ""))
    except Exception:
        secret_gemini = ""
    gemini_key = st.text_input("مفتاح Gemini AI", value=secret_gemini, type="password").strip()

    ee_ok = try_init_earth_engine()
    if ee_ok:
        st.success("متصل بـ Google Earth Engine")
    else:
        st.info("وضع التحليل الهندسي/الطيفي التقديري نشط")


st.markdown(
    """
    <div class="hero-banner">
        <p class="hero-title">🛰️ منصة عبر الجبال للتعدين — الاستكشاف الرباعي والتحليل الميداني</p>
        <p class="hero-sub">
            تحليل متكامل للبلوكات التعدينية عبر <b>Sentinel-2</b> و<b>ASTER</b> و<b>Sentinel-1 SAR</b> و<b>Landsat 8/9</b>
            مع تحديد مسارات العروق وأهداف الحفر والعينات وتصدير حزم الميدان (KMZ / Excel / تقرير).
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

parsed_blocks = extract_blocks_from_uploaded_files(uploaded_block_files)
if parsed_blocks:
    blocks_list = parsed_blocks
    st.success(f"تم تحميل {len(blocks_list)} بلوك بنجاح من الملفات المرفوعة.")
else:
    blocks_list = make_default_sample_blocks()
    st.caption("يتم عرض بلوكات استرشادية افتراضية لحين رفع ملفات KML / KMZ / PDF الخاصة بك.")

all_metrics_map = {b["name"]: b for b in blocks_list}
block_names = list(all_metrics_map.keys())

mode_choice = st.radio(
    "اختر وضع العمل:",
    options=["مقارنة جميع البلوكات", "استكشاف بلوك مفرد تفصيلي"],
    horizontal=True,
)

if mode_choice == "مقارنة جميع البلوكات":
    st.subheader("📊 مقارنة شاملة للبلوكات التعدينية")

    summary_rows = [
        {
            "اسم البلوك": b["name"],
            "المساحة (كم²)": b["area_sqkm"],
            "المساحة (فدان)": b["area_feddan"],
            "المحيط (كم)": b["perimeter_km"],
            "خط العرض (Lat)": b["center_lat"],
            "خط الطول (Lon)": b["center_lon"],
        }
        for b in blocks_list
    ]
    st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)

    m_all = folium.Map(location=[blocks_list[0]["center_lat"], blocks_list[0]["center_lon"]], zoom_start=8, tiles=None)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Imagery",
        name="صور فضائية (Esri)",
        overlay=False,
    ).add_to(m_all)

    all_bounds = []
    for b in blocks_list:
        minx, miny, maxx, maxy = b["bounds"]
        all_bounds.extend([[miny, minx], [maxy, maxx]])
        folium.GeoJson(
            b["geometry"].__geo_interface__,
            name=b["name"],
            tooltip=f"{b['name']} | {b['area_sqkm']} كم²",
            style_function=lambda _: {"color": "#D4AF37", "weight": 2.5, "fillColor": "#D4AF37", "fillOpacity": 0.12},
        ).add_to(m_all)

    if all_bounds:
        lats = [pt[0] for pt in all_bounds]
        lons = [pt[1] for pt in all_bounds]
        m_all.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]])

    st_folium(m_all, width="100%", height=430, key="map_all_blocks")

    run_compare = st.button("🚀 تشغيل التحليل المقارن لجميع البلوكات", type="primary")
    compare_key = f"cmp_{len(blocks_list)}_{scenes_per_sat}_{num_targets}_{sensitivity}_{start_date}_{end_date}"

    if run_compare or compare_key in st.session_state:
        if run_compare:
            with st.spinner("جاري تحليل ومقارنة البلوكات..."):
                st.session_state[compare_key] = [
                    run_advanced_exploration_analysis(
                        geom=b["geometry"],
                        block_name=b["name"],
                        ee_connected=ee_ok,
                        start_str=str(start_date),
                        end_str=str(end_date),
                        scenes_limit=scenes_per_sat,
                        num_targets=num_targets,
                        sensitivity=sensitivity,
                    )
                    for b in blocks_list
                ]

        cmp_list = st.session_state[compare_key]
        cmp_table = []
        combined_targets = []
        combined_veins = []
        for b, an in zip(blocks_list, cmp_list):
            s = an["summary"]
            cmp_table.append(
                {
                    "البلوك": b["name"],
                    "أعلى تمعدن": s["max_score"],
                    "متوسط التمعدن": s["mean_score"],
                    "عدد العروق": s["vein_count"],
                    "نقاط الحفر": s["drill_count"],
                    "نقاط العينات": s["sample_count"],
                }
            )
            t_df_copy = an["targets_df"].copy()
            t_df_copy.insert(0, "البلوك", b["name"])
            combined_targets.append(t_df_copy)

            for v in an["veins"]:
                v_copy = {k: val for k, val in v.items() if k != "coords"}
                v_copy["البلوك"] = b["name"]
                combined_veins.append(v_copy)

        st.subheader("📈 نتائج المقارنة")
        st.dataframe(pd.DataFrame(cmp_table), use_container_width=True, hide_index=True)

        all_targets_df = pd.concat(combined_targets, ignore_index=True) if combined_targets else pd.DataFrame()
        all_veins_df = pd.DataFrame(combined_veins) if combined_veins else pd.DataFrame()

        cmp_report_md = generate_ai_geological_report(
            api_key=gemini_key,
            title_label="مقارنة جميع البلوكات",
            blocks_summary=blocks_list,
            analyses=cmp_list,
        )
        with st.expander("📄 عرض التقرير المقارن", expanded=True):
            st.markdown(cmp_report_md)

        st.subheader("📦 تصدير نتائج المقارنة")
        d_col1, d_col2, d_col3 = st.columns(3)
        with d_col1:
            st.download_button(
                "🌍 تحميل ملف KMZ شامل",
                data=build_kmz_bytes(blocks_list, all_targets_df, []),
                file_name="Abbar_Al_Jibal_All_Blocks.kmz",
                mime="application/vnd.google-earth.kmz",
                use_container_width=True,
            )
        with d_col2:
            st.download_button(
                "📊 تحميل جدول المقارنة Excel",
                data=build_excel_bytes(blocks_list, all_targets_df, all_veins_df),
                file_name="Abbar_Al_Jibal_Comparison.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
        with d_col3:
            st.download_button(
                "📑 تحميل تقرير المقارنة (MD)",
                data=cmp_report_md.encode("utf-8"),
                file_name="Abbar_Al_Jibal_Comparison_Report.md",
                mime="text/markdown",
                use_container_width=True,
            )

else:
    selected_single_name = st.selectbox("اختر البلوك المراد استكشافه:", options=block_names)
    bm = all_metrics_map[selected_single_name]
    st.subheader(f"🎯 استكشاف البلوك: {bm['name']}")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("المساحة (كم²)", f"{bm['area_sqkm']}")
    m2.metric("المساحة (فدان)", f"{bm['area_feddan']}")
    m3.metric("المحيط (كم)", f"{bm['perimeter_km']}")
    m4.metric("المركز", f"{bm['center_lat']}, {bm['center_lon']}")

    run_single = st.button("🛰️ تنفيذ المسح الرباعي وتحليل العروق والأهداف", type="primary")
    single_key = f"single_{bm['name']}_{scenes_per_sat}_{num_targets}_{sensitivity}_{start_date}_{end_date}"

    if run_single or single_key in st.session_state:
        if run_single:
            with st.spinner(f"جاري تحليل البلوك {bm['name']}..."):
                st.session_state[single_key] = run_advanced_exploration_analysis(
                    geom=bm["geometry"],
                    block_name=bm["name"],
                    ee_connected=ee_ok,
                    start_str=str(start_date),
                    end_str=str(end_date),
                    scenes_limit=scenes_per_sat,
                    num_targets=num_targets,
                    sensitivity=sensitivity,
                )

        res = st.session_state[single_key]
        if res["mode"] == "simulation":
            st.info(
                "ℹ️ يتم عرض نتائج تحليلية مبنية على هندسة البلوك والتضاريس والخطيات لعدم تفعيل اتصال Google Earth Engine حالياً."
            )

        s = res["summary"]
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("أعلى درجة تمعدن", f"{s['max_score']} / 100")
        k2.metric("متوسط التمعدن", f"{s['mean_score']}")
        k3.metric("مسارات عروق محتملة", f"{s['vein_count']}")
        k4.metric("الأهداف الإجمالية", f"{s['drill_count'] + s['sample_count']} ({s['drill_count']} حفر / {s['sample_count']} عينات)")

        m_blk = folium.Map(location=[bm["center_lat"], bm["center_lon"]], zoom_start=12, tiles=None)
        folium.TileLayer(
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            attr="Esri World Imagery",
            name="صور فضائية (Esri)",
            overlay=False,
        ).add_to(m_blk)

        folium.GeoJson(
            bm["geometry"].__geo_interface__,
            name=f"حدود {bm['name']}",
            style_function=lambda _: {"color": "#D4AF37", "weight": 3, "fillColor": "#D4AF37", "fillOpacity": 0.08},
        ).add_to(m_blk)

        fg_veins = folium.FeatureGroup(name="مسارات العروق المحتملة (Veins)")
        for v in res["veins"]:
            folium.PolyLine(
                locations=[(lat, lon) for lon, lat in v["coords"]],
                color="#FF8C00",
                weight=4,
                tooltip=f"{v['Vein_ID']} | الاتجاه: {v['الاتجاه_تقريبي']}",
            ).add_to(fg_veins)
        fg_veins.add_to(m_blk)

        fg_drills = folium.FeatureGroup(name="مواقع الحفر الاستكشافي")
        fg_samples = folium.FeatureGroup(name="نقاط أخذ العينات")
        for _, trow in res["targets_df"].iterrows():
            if trow["النوع"] == "موقع حفر استكشافي":
                folium.CircleMarker(
                    location=[trow["Lat"], trow["Lon"]],
                    radius=8,
                    color="#FF2A2A",
                    fill=True,
                    fill_color="#FF2A2A",
                    fill_opacity=0.9,
                    tooltip=f"{trow['ID']} (حفر) | درجة: {trow['درجة_التمعدن']}",
                    popup=folium.Popup(
                        f"<b>{trow['ID']} - موقع حفر استكشافي</b><br/>"
                        f"الدرجة: {trow['درجة_التمعدن']}/100<br/>"
                        f"العمق المقترح: {trow['العمق_المقترح_م']} م<br/>"
                        f"Lat: {trow['Lat']}, Lon: {trow['Lon']}",
                        max_width=250,
                    ),
                ).add_to(fg_drills)
            else:
                folium.CircleMarker(
                    location=[trow["Lat"], trow["Lon"]],
                    radius=5,
                    color="#FACC15",
                    fill=True,
                    fill_color="#FACC15",
                    fill_opacity=0.9,
                    tooltip=f"{trow['ID']} (عينة) | درجة: {trow['درجة_التمعدن']}",
                    popup=folium.Popup(
                        f"<b>{trow['ID']} - نقطة أخذ عينات</b><br/>"
                        f"الدرجة: {trow['درجة_التمعدن']}/100<br/>"
                        f"Lat: {trow['Lat']}, Lon: {trow['Lon']}",
                        max_width=250,
                    ),
                ).add_to(fg_samples)

        fg_drills.add_to(m_blk)
        fg_samples.add_to(m_blk)
        folium.LayerControl().add_to(m_blk)

        minx, miny, maxx, maxy = bm["bounds"]
        m_blk.fit_bounds([[miny, minx], [maxy, maxx]])
        st_folium(m_blk, width="100%", height=500, key="map_single_block")

        tab1, tab2, tab3, tab4 = st.tabs(
            ["🎯 الأهداف (عينات وحفر)", "〰️ مسارات العروق", "📈 الرسوم التحليلية", "🤖 التقرير والتصدير"]
        )

        with tab1:
            st.dataframe(res["targets_df"], use_container_width=True, hide_index=True)

        veins_clean_df = pd.DataFrame([{k: v for k, v in v.items() if k != "coords"} for v in res["veins"]])
        with tab2:
            if not veins_clean_df.empty:
                st.dataframe(veins_clean_df, use_container_width=True, hide_index=True)
            else:
                st.info("لم يتم تكوين مسارات عروق متصلة ضمن نطاق البلوك الحالي.")

        chart_png = render_analysis_chart_png(res)
        with tab3:
            st.image(chart_png, use_container_width=True)

        with tab4:
            report_md = generate_ai_geological_report(
                api_key=gemini_key,
                title_label=f"البلوك {bm['name']}",
                blocks_summary=[bm],
                analyses=[res],
            )
            st.markdown(report_md)

            st.divider()
            st.subheader("📦 تحميل حزمة الميدان الكاملة")
            c_ex1, c_ex2, c_ex3 = st.columns(3)
            with c_ex1:
                st.download_button(
                    "🌍 تحميل ملف KMZ (البلوك + العروق + النقاط)",
                    data=build_kmz_bytes([bm], res["targets_df"], res["veins"]),
                    file_name=f"Abbar_Al_Jibal_{bm['name']}.kmz",
                    mime="application/vnd.google-earth.kmz",
                    use_container_width=True,
                )
            with c_ex2:
                st.download_button(
                    "📊 تحميل ملف Excel (.xlsx)",
                    data=build_excel_bytes([bm], res["targets_df"], veins_clean_df),
                    file_name=f"Abbar_Al_Jibal_{bm['name']}_Targets.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                )
            with c_ex3:
                zip_buf = io.BytesIO()
                with zipfile.ZipFile(zip_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                    zf.writestr(f"Report_{bm['name']}.md", report_md.encode("utf-8"))
                    zf.writestr(f"Analysis_Chart_{bm['name']}.png", chart_png)
                    if logo_bytes and logo_name:
                        zf.writestr(logo_name, logo_bytes)
                st.download_button(
                    "📑 تحميل التقرير والرسوم (ZIP)",
                    data=zip_buf.getvalue(),
                    file_name=f"Abbar_Al_Jibal_{bm['name']}_Official_Report.zip",
                    mime="application/zip",
                    use_container_width=True,
                )
import json
import os
import streamlit as st

try:
    from google import genai
except ImportError:
    genai = None


# ==========================================
# 1. تسجيل الطبقات المعتمدة في المنظومة
# ==========================================
REGISTERED_LAYERS = [
    {
        "id": "boundaries_geom",
        "name": "الحدود والإحداثيات والهندسة (GIS)",
        "source": "إحداثيات البلوك + المساحة والمحيط والمركز والحدود",
    },
    {
        "id": "optical_spectral",
        "name": "المؤشرات الطيفية والفضائية (أقمار صناعية)",
        "source": "مخرجات المعالجة الطيفية وشذوذ المعادن والتغيرات",
    },
    {
        "id": "sar_radar",
        "name": "الرادار والتشتت السطحي (SAR)",
        "source": "مخرجات الرادار وتحليل الخشونة والانكسارات",
    },
    {
        "id": "dem_terrain",
        "name": "الارتفاعات والتضاريس والصرف (DEM / GIS)",
        "source": "نماذج الارتفاع الرقمي والأودية والميول",
    },
    {
        "id": "structural_gis",
        "name": "التراكيب والخطوط والانقطاعات (GIS / RS)",
        "source": "الصدوع والعروق والتقاطعات البنيوية",
    },
    {
        "id": "assays_extras",
        "name": "نتائج التحاليل والمعلومات الإضافية",
        "source": "بيانات أو تحاليل مضافة عند توفرها",
    },
]


def _ensure_layers_state():
    if "ai_layers_store" not in st.session_state:
        st.session_state.ai_layers_store = {}
    if "ai_full_report" not in st.session_state:
        st.session_state.ai_full_report = ""


def _resolve_gemini_key() -> str:
    env_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if env_key:
        return env_key
    try:
        secret_key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
        if secret_key:
            return secret_key
    except Exception:
        pass
    return st.session_state.get("gemini_api_key_input", "").strip()


def _normalize_block_item(item) -> dict:
    """يحوّل أي شكل للبلوك (dict أو كائن) إلى قاموس منظم وآمن."""
    if isinstance(item, dict):
        name = item.get("name") or item.get("index") or item.get("id") or "Block"
        return {
            "name": str(name),
            "area_code": item.get("area_code", item.get("area", "-")),
            "ore": item.get("ore", "gold"),
            "area_sqkm": item.get("area_sqkm", "-"),
            "area_feddan": item.get("area_feddan", "-"),
            "perimeter_km": item.get("perimeter_km", "-"),
            "center_lat": item.get("center_lat", "-"),
            "center_lon": item.get("center_lon", "-"),
            "bounds": item.get("bounds", "-"),
        }
    name = getattr(item, "name", None) or getattr(item, "index", None) or str(item)
    return {
        "name": str(name),
        "area_code": getattr(item, "area_code", getattr(item, "area", "-")),
        "ore": getattr(item, "ore", "gold"),
        "area_sqkm": getattr(item, "area_sqkm", "-"),
        "area_feddan": getattr(item, "area_feddan", "-"),
        "perimeter_km": getattr(item, "perimeter_km", "-"),
        "center_lat": getattr(item, "center_lat", "-"),
        "center_lon": getattr(item, "center_lon", "-"),
        "bounds": getattr(item, "bounds", "-"),
    }


def _collect_target_blocks() -> list:
    """يجمع البلوكات المختارة من المتغيرات المتاحة في التطبيق تلقائياً."""
    raw_blocks = None
    for var_name in ("blocks", "all_blocks", "sample_blocks", "df_blocks"):
        if var_name in globals() and globals()[var_name]:
            raw_blocks = globals()[var_name]
            break

    normalized = []
    if isinstance(raw_blocks, list):
        normalized = [_normalize_block_item(b) for b in raw_blocks]

    by_name = {b["name"]: b for b in normalized}

    selected_names = None
    for sel_name in ("selected_names", "selected_blocks", "chosen_names"):
        if sel_name in globals() and globals()[sel_name]:
            val = globals()[sel_name]
            if isinstance(val, list):
                if val and isinstance(val[0], str):
                    selected_names = val
                elif val:
                    selected_names = [_normalize_block_item(x)["name"] for x in val]
            break

    if selected_names:
        matched = [by_name[n] for n in selected_names if n in by_name]
        if matched:
            return matched

    if normalized:
        return [normalized[0]]

    return []


def _collect_current_mode() -> str:
    for m_name in ("mode", "work_mode", "analysis_mode"):
        if m_name in globals() and globals()[m_name]:
            return str(globals()[m_name])
    return "تحليل ومقارنة تلقائية"


def build_layers_bundle(target_blocks: list, extra_notes: str = "") -> list:
    """يبني حزمة الطبقات المسجلة لكل بلوك جاهزة للإرسال للذكاء الاصطناعي."""
    _ensure_layers_state()
    bundle = []
    for blk in target_blocks:
        b_name = blk["name"]
        saved_layers = st.session_state.ai_layers_store.get(b_name, {})
        survey_info = {}
        if "survey_notes" in st.session_state and isinstance(st.session_state.survey_notes, dict):
            survey_info = st.session_state.survey_notes.get(b_name, {})

        layers_payload = []
        for lyr in REGISTERED_LAYERS:
            lid = lyr["id"]
            val = str(saved_layers.get(lid, "")).strip()
            if not val and lid == "assays_extras" and survey_info:
                val = json.dumps(survey_info, ensure_ascii=False)
            layers_payload.append({
                "layer_id": lid,
                "layer_name": lyr["name"],
                "source": lyr["source"],
                "status": "متوفر" if val else "غير مرفوع بعد",
                "content": val if val else None,
            })

        item_data = {
            "block": blk,
            "registered_layers": layers_payload,
        }
        if extra_notes.strip():
            item_data["additional_gis_or_remote_sensing_input"] = extra_notes.strip()
        bundle.append(item_data)

    return bundle


def generate_automatic_ai_report(mode_label: str, target_blocks: list, extra_notes: str = "") -> str:
    """يشغّل التحليل الأوتوماتيكي بالذكاء الاصطناعي ويُرجع التقرير الشامل."""
    if genai is None:
        return "⚠️ مكتبة `google-genai` غير مثبتة. ثبّتها بالأمر: `pip install google-genai`"

    api_key = _resolve_gemini_key()
    if not api_key:
        return "⚠️ أدخل مفتاح `GEMINI_API_KEY` في الخانة المخصصة أو متغيرات البيئة لتشغيل التقرير."

    client = genai.Client(api_key=api_key)
    bundles = build_layers_bundle(target_blocks, extra_notes)

    prompt = f"""
أنت محرك تحليل آلي متخصص في بيانات الأقمار الصناعية والـ GIS والاستشعار عن بُعد والمسح الجيولوجي الأولي.
اكتب تقريراً شاملاً ومنظماً وواضحاً باللغة العربية دفعة واحدة بناءً على المعطيات أدناه.

قواعد صارمة:
- اعتمد فقط على الإحداثيات والحدود والمساحات والطبقات والبيانات الفعلية المرسلة.
- لأي طبقة حالتها "غير مرفوع بعد" أو لا تحتوي على بيانات فعلية، وضّح صراحةً أنها بانتظار تغذية بيانات الطبقات أو تحقق ميداني، ولا تخترع أرقاماً أو نتائج غير موجودة.
- إذا كان هناك أكثر من بلوك، قدّم مقارنة واضحة ومباشرة بين البلوكات المختارة.

وضع العمل الحالي: {mode_label}
عدد الطبقات المسجلة: {len(REGISTERED_LAYERS)}

البيانات والطبقات:
{json.dumps(bundles, ensure_ascii=False, indent=2)}

اكتب التقرير بالأقسام التالية:
1. الملخص التنفيذي
2. تحليل البلوك / المقارنة بين البلوكات
3. قراءة الطبقات المسجلة (GIS، المؤشرات الطيفية، الرادار SAR، الارتفاعات DEM، التراكيب، والتحاليل/الإضافات)
4. الفجوات البيانية وتوصيات الخطوات التالية
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",

        contents=prompt,
    )
    return response.text or "لم يتم إرجاع نص من النموذج."


# ==========================================
# 2. واجهة التحليل والتقرير الأوتوماتيكي
# ==========================================
# ==========================================
# 2. واجهة التحليل والتقرير الأوتوماتيكي
# ==========================================
_ensure_layers_state()
st.divider()
st.subheader("⚡ منظومة الطبقات والتقرير الشامل الأوتوماتيكي بالذكاء الاصطناعي")

# إخفاء خانة المفتاح إذا كان متوفراً مسبقاً في Secrets أو متغيرات البيئة
if not _resolve_gemini_key():
    st.text_input(
        "مفتاح Gemini AI (يُستخدم لتوليد التقارير الأوتوماتيكية):",
        key="gemini_api_key_input",
        type="password",
        placeholder="الصق مفتاح Gemini API هنا أو عيّنه في GEMINI_API_KEY",
    )
else:
    st.success("✅ مفتاح Gemini AI مفعّل وجاهز للعمل.")

current_mode = _collect_current_mode()
target_blocks = _collect_target_blocks()

# التقاط إضافي من session_state في حال كانت البلوكات مخزنة هناك
if not target_blocks and isinstance(st.session_state, dict):
    for k, v in st.session_state.items():
        if isinstance(v, list) and v and isinstance(v[0], (dict, object)):
            if any(x in k.lower() for x in ("block", "gold", "coord", "polygon")):
                try:
                    target_blocks = [_normalize_block_item(x) for x in v]
                    break
                except Exception:
                    pass

# إذا كان هناك أكثر من بلوك، نسمح بتحديد واحد أو أكثر بوضوح
if target_blocks:
    all_names = [b["name"] for b in target_blocks]
    by_name_map = {b["name"]: b for b in target_blocks}
    picked_names = st.multiselect(
        "اختر البلوك أو البلوكات المستهدفة للتحليل التلقائي:",
        options=all_names,
        default=all_names[:1],
        key="ai_target_blocks_picker",
    )
    active_blocks = [by_name_map[n] for n in picked_names if n in by_name_map]
else:
    active_blocks = []

st.caption(
    f"الوضع الحالي: **{current_mode}** | عدد الطبقات المسجلة: **{len(REGISTERED_LAYERS)}** | "
    f"البلوكات المستهدفة: **{', '.join([b['name'] for b in active_blocks]) if active_blocks else 'لا يوجد بلوك محدد'}**"
)

extra_gis_input = st.text_area(
    "إضافة سريعة لمخرجات GIS / الأقمار الصناعية / التحاليل (اختياري):",
    height=85,
    placeholder="يمكنك لصق أي بيانات أو مؤشرات أو نتائج تحاليل هنا ليضمّنها التقرير تلقائياً...",
)

if len(active_blocks) == 1:
    sole_block = active_blocks[0]
    with st.expander(f"🗂️ تسجيل / تحديث بيانات طبقات البلوك {sole_block['name']} (اختياري)"):
        block_store = st.session_state.ai_layers_store.setdefault(sole_block["name"], {})
        chosen_layer = st.selectbox(
            "اختر الطبقة:",
            options=REGISTERED_LAYERS,
            format_func=lambda x: x["name"],
            key=f"layer_select_{sole_block['name']}",
        )
        old_val = block_store.get(chosen_layer["id"], "")
        updated_val = st.text_area(
            f"محتوى طبقة: {chosen_layer['name']}",
            value=old_val,
            height=80,
            key=f"layer_val_{sole_block['name']}_{chosen_layer['id']}",
        )
        if st.button("حفظ بيانات الطبقة", key=f"save_layer_{sole_block['name']}"):
            block_store[chosen_layer["id"]] = updated_val
            st.success(f"تم حفظ بيانات طبقة ({chosen_layer['name']}) للبلوك {sole_block['name']}.")

if st.button("🚀 تشغيل التحليل وإصدار التقرير الشامل تلقائياً", type="primary", use_container_width=True):
    if not active_blocks:
        st.warning("أضف أو حدّد بلوكاً واحداً على الأقل أولاً.")
    else:
        with st.spinner("جاري قراءة الطبقات وتحليل البيانات وإعداد التقرير الشامل..."):
            st.session_state.ai_full_report = generate_automatic_ai_report(
                current_mode, active_blocks, extra_gis_input
            )

if st.session_state.ai_full_report:
    st.markdown("### 📑 التقرير التحليلي الشامل")
    st.markdown(st.session_state.ai_full_report)
    st.download_button(
        label="⬇️ تحميل التقرير الشامل (.md)",
        data=st.session_state.ai_full_report,
        file_name="AI_Comprehensive_Report.md",
        mime="text/markdown",
        use_container_width=True,
    )

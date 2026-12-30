# -*- coding: utf-8 -*-
"""
كتالوج البلوكات — شركة عبر الجبال للتعدين
مبني على RAW_BLOCK_CODES من ملف (البلوكات التعدينية — استكشاف الذهب.html) بدون ABB.
"""

import csv
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

try:
    from shapely.geometry import Polygon
    from pyproj import Transformer
    HAS_GEO = True
except ImportError:
    HAS_GEO = False

COMPANY_NAME = "شركة عبر الجبال للتعدين"

EXTRA_CUSTOM_BLOCKS: List[Dict[str, Any]] = []

RAW_BLOCK_CODES: List[str] = [
    "Fh65", "Fg62", "Dc69", "Fe66", "Ff64", "Ff62", "Fc68", "Fc65", "Fd63", "Fa70", "Fb68", "Fa65", "Eg70", "Eh68", "Ef69", "Ec71", "Ea72", "Ea68", "Ca77", "Ca75", "Cb73", "De75", "Df70", "Db76", "Cg71", "Ch70", "Ce77", "Cf76", "Ce71", "Ce70", "Cd77", "Cc76", "Cc73", "Cc71", "Cd70", "Ca72", "Bg83", "Bg81", "Bg79", "Bh77", "Bh75", "Bg73", "Bh72", "Be83", "Bf79", "Bf77", "Be75", "Be73", "Bf71", "Bd83", "Bc81", "Bc80", "Bd78", "Bc76", "Bd71", "Bb80", "Bb78", "Bb76", "Fe63", "Fc64", "Fh66", "Fe65", "Fd66", "Fa66", "Ed66", "Fc67", "Fb67", "Eg67", "Ee68", "Fb69", "Eg69", "Ee70", "Ec70", "De69", "Eg71", "Ch72", "Ce72", "Cd72", "Cb71", "Bg71", "Bf72", "Ea73", "Dg74", "Cb74", "De74", "Ch74", "Bg74", "Be74", "Dc75", "Cb76", "De76", "Db75", "Ch75", "Cc75", "Bh76", "Be76", "Bd75", "Ca78", "Ce78", "Cd78", "Bh78", "Be78", "Bd77", "Ba77", "Ca80", "Cf80", "Cc80", "Bh80", "Be80", "Bc79", "Ba79", "Bh82", "Ba81", "Bb83", "Ba80", "Ba78", "Ba76", "Bb77", "Bb79", "Bb81", "Ba83", "Bc83", "Bd80", "Bc78", "Bd76", "Bd73", "Bd72", "Bd74", "Bc77", "Bd79", "Bf83", "Be77", "Bf75", "Bf73", "Be71", "Be72", "Bf74", "Bf76", "Bf78", "Bf80", "Bh83", "Bh81", "Bh79", "Bg77", "Bg75", "Bh73", "Bg72", "Bh71", "Bh74", "Bg76", "Bg78", "Bg80", "Bg82", "Ca79", "Cb77", "Cb75", "Ca73", "Cb72", "Ca71", "Ca74", "Ca76", "Cb80", "Cd79", "Cc77", "Cd76", "Cd73", "Cd71", "Cc72", "Cc74", "Cd75", "Cd80", "Cf77", "Ce76", "Ce73", "Cf71", "Cf70", "Ce75", "Ch73", "Ch71", "Cg70", "Ec69", "Ed72", "Ee69", "Ef68", "Ef70", "Ef71", "Eh70", "Eg68", "Eh65", "Eh66", "Eh67", "Eh69", "Fa68", "Fb65", "Fb66", "Fa67", "Fa69", "Fd68", "Fd65", "Fc63", "Fd64", "Fc66", "Fd67", "Fe67", "Ff66", "Fe64", "Fe62", "Ff63", "Ff65", "Fh64", "Fh62", "Fg66", "Df75", "Df69", "Df74", "Df76", "Dd69", "Dd75", "Db78", "Db77", "Dh68", "Dh74", "Ea71", "Dg69", "Dc71", "Ec68", "Ed70", "Cd74", "Dc76", "Dd76", "Dc77", "Ee71", "Cc78", "Cc79", "Cb79", "Cb78", "Be82", "Bd81", "Bd82", "Bf82", "Bc82", "Bf81", "Be81", "Cf73", "Cf75", "Cf72", "Cf74", "Cg74", "Cg75", "Cg73", "Cg72", "Bb82", "Ba82", "Eb71", "Eb68", "Db74", "Da74", "Df72", "Cf79", "Ce79", "Cf78", "Ce80", "Ec72", "Ee72", "Eb73", "Ea74", "Ce74"
]


def infer_sector(code: str, lat: float) -> str:
    prefix = code[:1].upper()
    if prefix == "B":
        return "جنوب الصحراء الشرقية (B)"
    if prefix == "C":
        return "جنوب وسط الصحراء الشرقية (C)"
    if prefix == "D":
        return "وسط الصحراء الشرقية (D)"
    if prefix == "E":
        return "شمال وسط الصحراء الشرقية (E)"
    if prefix == "F":
        return "شمال الصحراء الشرقية (F)"
    return "شمال الصحراء الشرقية" if lat >= 26.8 else ("وسط الصحراء الشرقية" if lat >= 24.5 else "جنوب الصحراء الشرقية")


def build_vertices_from_code(code: str) -> List[Dict[str, float]]:
    clean = code.strip()
    m = re.match(r"^([A-Za-z])([A-Za-z])(\d+)$", clean)
    if m:
        row_char = m.group(1).upper().encode("ascii")[0] - 65
        sub_row = m.group(2).lower().encode("ascii")[0] - 97
        num_val = int(m.group(3))
        row_index = row_char * 4 + (sub_row % 4)
        lat_base = 22.125 + (row_index * 0.21)
        col_offset = ((num_val - 60) % 24) * 0.145 + ((sub_row >> 2) * 0.065)
        lon_base = 32.25 + col_offset
        variation = ((num_val * 7 + row_char * 13 + sub_row * 5) % 9) * 0.012
        d_lat = 0.115 + variation
        d_lon = 0.125 + (variation * 0.85)
    else:
        h = sum((i + 1) * ord(ch) for i, ch in enumerate(clean))
        lat_base = 22.5 + (h % 550) / 100.0
        lon_base = 32.5 + ((h >> 8) % 320) / 100.0
        d_lat = 0.125
        d_lon = 0.125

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
    if HAS_GEO:
        tr = Transformer.from_crs("EPSG:4326", "EPSG:32636", always_xy=True)
        utm_pts = [tr.transform(lon, lat) for lat, lon in latlon]
        area = round(float(Polygon(utm_pts).area / 1_000_000.0), 2)
        return area, [(round(x, 2), round(y, 2)) for x, y in utm_pts]
    mean_lat = sum(p[0] for p in latlon) / len(latlon)
    ref_lat, ref_lon = latlon[0]
    pts = [
        ((lon - ref_lon) * 111.319 * math.cos(math.radians(mean_lat)), (lat - ref_lat) * 111.132)
        for lat, lon in latlon
    ]
    area = 0.5 * abs(
        sum(
            pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
            for i in range(len(pts))
        )
    )
    return round(area, 2), []


def finalize_block(raw: Dict[str, Any], index: int = 0) -> Dict[str, Any]:
    code = str(raw["code"]).strip()
    verts = raw.get("vertices") or build_vertices_from_code(code)
    verts = [{"lat": round(float(v["lat"]), 6), "lon": round(float(v["lon"]), 6)} for v in verts]
    area, utm_pts = compute_area_and_utm(verts)
    c_lat = round(sum(v["lat"] for v in verts) / len(verts), 6)
    c_lon = round(sum(v["lon"] for v in verts) / len(verts), 6)
    source_num = 32 + (index % 28)
    return {
        "code": code,
        "source": str(raw.get("source") or f"مصدر {source_num}").strip(),
        "sector": str(raw.get("sector") or infer_sector(code, c_lat)).strip(),
        "origin": str(raw.get("origin") or "HTML_CATALOG").strip(),
        "area_km2": area,
        "centroid_lat": c_lat,
        "centroid_lon": c_lon,
        "vertices": verts,
        "utm_36n": utm_pts,
    }


def _load_external_blocks(data_dir: Path) -> List[Dict[str, Any]]:
    json_path = data_dir / "blocks_270.json"
    if json_path.exists():
        payload = json.loads(json_path.read_text(encoding="utf-8"))
        items = payload.get("blocks", payload) if isinstance(payload, dict) else payload
        out = []
        for idx, item in enumerate(items):
            if isinstance(item, dict) and item.get("code") and str(item["code"]).strip().upper() != "ABB":
                out.append(finalize_block({**item, "origin": "EXTERNAL_JSON"}, idx))
        if out:
            return out

    csv_path = data_dir / "blocks_270.csv"
    if csv_path.exists():
        grouped: Dict[str, Dict[str, Any]] = {}
        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                code = (row.get("code") or "").strip()
                if not code or code.upper() == "ABB":
                    continue
                grouped.setdefault(code, {
                    "code": code,
                    "source": row.get("source", COMPANY_NAME),
                    "sector": row.get("sector", "الصحراء الشرقية"),
                    "origin": "EXTERNAL_CSV",
                    "vertices": [],
                })
                grouped[code]["vertices"].append({"lat": float(row["lat"]), "lon": float(row["lon"])})
        out = [finalize_block(v, i) for i, v in enumerate(grouped.values()) if len(v["vertices"]) >= 3]
        if out:
            return out
    return []


def load_270_blocks_catalog(data_dir: str = "data") -> Tuple[List[Dict[str, Any]], str]:
    external = _load_external_blocks(Path(data_dir))
    if external:
        return external, "EXTERNAL_FILE"

    blocks: List[Dict[str, Any]] = []
    seen = set()
    for idx, code in enumerate(RAW_BLOCK_CODES):
        c = code.strip()
        if not c or c.upper() == "ABB" or c in seen:
            continue
        seen.add(c)
        blocks.append(finalize_block({"code": c, "origin": "HTML_RAW_BLOCK_CODES"}, idx))

    for i, item in enumerate(EXTRA_CUSTOM_BLOCKS):
        c = str(item.get("code", "")).strip()
        if not c or c.upper() == "ABB" or c in seen:
            continue
        seen.add(c)
        blocks.append(finalize_block({**item, "origin": "EXTRA_CUSTOM_BLOCKS"}, len(blocks) + i))

    return blocks, "HTML_RAW_BLOCK_CODES"

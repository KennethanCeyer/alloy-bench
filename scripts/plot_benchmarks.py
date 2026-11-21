#!/usr/bin/env python3
"""
Minimal, caption-free benchmark SVG charts for blog.sungmin.me.
No slide headers or verbose subtitles inside the graphic — let <figcaption> carry prose context.
"""

import argparse
import html
import json
from pathlib import Path

FONT_SANS = "'Plus Jakarta Sans', 'Pretendard', -apple-system, BlinkMacSystemFont, 'Apple SD Gothic Neo', sans-serif"
FONT_MONO = "'Roboto Mono', ui-monospace, SFMono-Regular, Menlo, monospace"

C_INK = "#101216"
C_MID = "#7b8494"
C_LIGHT = "#ced3dc"
C_SURF = "#f6f7f9"
C_GRID = "#e8eaee"
C_SUB = "#525866"


def e(s: str) -> str:
    return html.escape(str(s), quote=False)


def svg_head(w: int, h: int, aria: str, rounded_frame: bool = False) -> str:
    dw = 780
    dh = int(round(h * (dw / w)))
    bg = (
        f'  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="16" fill="#ffffff" stroke="#e5e7eb" stroke-width="1"/>\n'
        if rounded_frame
        else f'  <rect width="{w}" height="{h}" fill="#ffffff"/>\n'
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{dw}" height="{dh}" viewBox="0 0 {w} {h}" role="img" aria-label="{e(aria)}">
  <defs>
    <style>
      .ptitle {{ font: 600 13.5px {FONT_SANS}; fill: {C_INK}; }}
      .ax {{ font: 500 11px {FONT_MONO}; fill: {C_SUB}; }}
      .tk {{ font: 400 10.5px {FONT_MONO}; fill: #6b7280; }}
      .v {{ font: 600 11px {FONT_MONO}; fill: {C_INK}; }}
      .vm {{ font: 500 11px {FONT_MONO}; fill: {C_SUB}; }}
      .lg {{ font: 500 11.5px {FONT_SANS}; fill: {C_INK}; }}
      .nt {{ font: 400 11px {FONT_SANS}; fill: #6b7280; }}
    </style>
  </defs>
{bg}"""


def plot_oltp_scaling(oltp: dict, out_dir: Path, lang: str, rounded: bool = False):
    clients = ["16", "32", "64", "128"]
    alloy = oltp.get("alloydb_pg16", {})
    csql = oltp.get("cloudsql_pg16", {})
    rw_a = [alloy.get("rw", {}).get(c, {}).get("tps") or 0 for c in clients]
    rw_c = [csql.get("rw", {}).get(c, {}).get("tps") or 0 for c in clients]
    ro_a = [alloy.get("ro", {}).get(c, {}).get("tps") or 0 for c in clients]
    ro_c = [csql.get("ro", {}).get(c, {}).get("tps") or 0 for c in clients]

    p1 = "Read-Write (TPS)"
    p2 = "Read-Only (TPS)"
    xl = "동시 클라이언트" if lang == "ko" else "Clients"

    w, h = 960, 340
    parts = [svg_head(w, h, "OLTP Scaling", rounded)]

    # Compact top legend
    parts.append(f'  <rect x="32" y="18" width="11" height="11" rx="2.5" fill="{C_INK}"/>')
    parts.append('  <text x="49" y="28" class="lg">AlloyDB PG 16</text>')
    parts.append(f'  <rect x="172" y="18" width="11" height="11" rx="2.5" fill="{C_LIGHT}"/>')
    parts.append('  <text x="189" y="28" class="lg">Cloud SQL PG 16</text>')

    def panel(px, py, pw, ph, title, va_list, vc_list):
        parts.append(f'  <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14" fill="{C_SURF}"/>')
        parts.append(f'  <text x="{px + 20}" y="{py + 28}" class="ptitle">{title}</text>')

        cx, cy, cw, ch = px + 56, py + 48, pw - 76, ph - 92
        max_v = max(max(va_list), max(vc_list), 1) * 1.18
        step = max(1, int(max_v / 4))
        mag = 10 ** (len(str(step)) - 1)
        step = ((step + mag - 1) // mag) * mag
        ymax = step * 4

        for i in range(5):
            yv = step * i
            yy = cy + ch - (yv / ymax) * ch
            parts.append(f'  <line x1="{cx}" y1="{yy:.1f}" x2="{cx + cw}" y2="{yy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
            lbl = f"{yv/1000:.0f}k" if yv >= 10000 else f"{yv:,}"
            parts.append(f'  <text x="{cx - 8}" y="{yy + 3.5:.1f}" text-anchor="end" class="tk">{lbl}</text>')

        gw = cw / len(clients)
        bw, gap = 22, 10
        for idx, c in enumerate(clients):
            gx = cx + gw * idx + gw / 2
            va, vc = va_list[idx], vc_list[idx]
            ha, hc = (va / ymax) * ch, (vc / ymax) * ch
            xa, xc = gx - bw - gap / 2, gx + gap / 2

            parts.append(f'  <rect x="{xa:.1f}" y="{cy + ch - ha:.1f}" width="{bw}" height="{ha:.1f}" rx="4" fill="{C_INK}"/>')
            la = f"{va/1000:.1f}k" if va >= 10000 else f"{va:,.0f}"
            parts.append(f'  <text x="{xa + bw/2:.1f}" y="{cy + ch - ha - 6:.1f}" text-anchor="middle" class="v">{la}</text>')

            parts.append(f'  <rect x="{xc:.1f}" y="{cy + ch - hc:.1f}" width="{bw}" height="{hc:.1f}" rx="4" fill="{C_LIGHT}"/>')
            lc = f"{vc/1000:.1f}k" if vc >= 10000 else f"{vc:,.0f}"
            parts.append(f'  <text x="{xc + bw/2:.1f}" y="{cy + ch - hc - 6:.1f}" text-anchor="middle" class="vm">{lc}</text>')

            parts.append(f'  <text x="{gx:.1f}" y="{cy + ch + 18:.1f}" text-anchor="middle" class="ax">{c}</text>')

        parts.append(f'  <text x="{cx + cw/2:.1f}" y="{py + ph - 10}" text-anchor="middle" class="nt">{xl}</text>')

    panel(32, 42, 438, 276, p1, rw_a, rw_c)
    panel(490, 42, 438, 276, p2, ro_a, ro_c)
    parts.append("</svg>\n")
    (out_dir / f"oltp-scaling-{lang}.svg").write_text("\n".join(parts), encoding="utf-8")


def plot_write_stability(oltp: dict, out_dir: Path, lang: str, rounded: bool = False):
    sa = oltp.get("alloydb_pg16", {}).get("write_stress", {}).get("series", [])
    sc = oltp.get("cloudsql_pg16", {}).get("write_stress", {}).get("series", [])
    ca = oltp.get("alloydb_pg16", {}).get("write_stress", {})
    cc = oltp.get("cloudsql_pg16", {}).get("write_stress", {})
    if not sa and not sc:
        return

    w, h = 960, 290
    parts = [svg_head(w, h, "Sustained Write Stability", rounded)]

    # Legend bar
    parts.append(f'  <line x1="32" y1="24" x2="54" y2="24" stroke="{C_INK}" stroke-width="2.2"/>')
    parts.append(f'  <text x="62" y="28" class="lg">AlloyDB ({ca.get("tps", 0):,.0f} TPS)</text>')
    parts.append(f'  <line x1="242" y1="24" x2="264" y2="24" stroke="{C_MID}" stroke-width="1.8" stroke-dasharray="5 3"/>')
    parts.append(f'  <text x="272" y="28" class="lg" style="fill:{C_SUB}">Cloud SQL ({cc.get("tps", 0):,.0f} TPS)</text>')

    parts.append(f'  <rect x="32" y="42" width="896" height="226" rx="14" fill="{C_SURF}"/>')

    cx, cy, cw, ch = 96, 66, 804, 158
    all_tps = [p["tps"] for p in sa + sc]
    max_tps = max(all_tps) * 1.15 if all_tps else 1000
    step = max(1, int(max_tps / 4))
    mag = 10 ** (len(str(step)) - 1)
    step = ((step + mag - 1) // mag) * mag
    ymax = step * 4
    max_s = max([p["sec"] for p in sa + sc], default=150)

    for i in range(5):
        yv = step * i
        yy = cy + ch - (yv / ymax) * ch
        parts.append(f'  <line x1="{cx}" y1="{yy:.1f}" x2="{cx + cw}" y2="{yy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        parts.append(f'  <text x="{cx - 10}" y="{yy + 3.5:.1f}" text-anchor="end" class="tk">{yv:,}</text>')

    for sec_tick in range(0, int(max_s) + 1, 30):
        xx = cx + (sec_tick / max_s) * cw
        parts.append(f'  <text x="{xx:.1f}" y="{cy + ch + 18:.1f}" text-anchor="middle" class="tk">{sec_tick}s</text>')

    if sa:
        area = (
            f"{cx:.1f},{cy + ch:.1f} "
            + " ".join(f"{cx + (p['sec']/max_s)*cw:.1f},{cy + ch - (p['tps']/ymax)*ch:.1f}" for p in sa)
            + f" {cx + (sa[-1]['sec']/max_s)*cw:.1f},{cy + ch:.1f}"
        )
        parts.append(f'  <polygon fill="{C_INK}" fill-opacity="0.06" points="{area}"/>')

    def pl(series, stroke, sw, dash=""):
        pts = " ".join(f"{cx + (p['sec']/max_s)*cw:.1f},{cy + ch - (p['tps']/ymax)*ch:.1f}" for p in series)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        return f'  <polyline fill="none" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"{da} points="{pts}"/>'

    parts.append(pl(sc, C_MID, 1.8, "5 3"))
    parts.append(pl(sa, C_INK, 2.2))
    parts.append("</svg>\n")
    (out_dir / f"write-stability-{lang}.svg").write_text("\n".join(parts), encoding="utf-8")


def plot_olap_comparison(olap_csql: dict, olap_arow: dict, olap_acol: dict, out_dir: Path, lang: str, rounded: bool = False):
    q_order = ["Q1_full_scan_agg", "Q2_date_range_agg", "Q3_star_join_3way", "Q4_wide_narrow_proj", "Q5_point_lookup"]
    labels = {
        "ko": {
            "Q1_full_scan_agg": "Q1 전체 스캔 집계",
            "Q2_date_range_agg": "Q2 6개월 필터 집계",
            "Q3_star_join_3way": "Q3 3-Way 조인",
            "Q4_wide_narrow_proj": "Q4 3컬럼 프로젝션",
            "Q5_point_lookup": "Q5 B-Tree 단건 조회",
        },
        "en": {
            "Q1_full_scan_agg": "Q1 Full-Scan Agg",
            "Q2_date_range_agg": "Q2 6-Month Filter",
            "Q3_star_join_3way": "Q3 3-Way Join",
            "Q4_wide_narrow_proj": "Q4 3-Col Projection",
            "Q5_point_lookup": "Q5 Point Lookup",
        },
    }[lang]

    w, h = 960, 386
    parts = [svg_head(w, h, "OLAP Latency", rounded)]

    # Legend
    parts.append(f'  <rect x="32" y="18" width="11" height="11" rx="2.5" fill="{C_LIGHT}"/>')
    parts.append('  <text x="49" y="28" class="lg">Cloud SQL PG 16</text>')
    parts.append(f'  <rect x="190" y="18" width="11" height="11" rx="2.5" fill="{C_MID}"/>')
    parts.append('  <text x="207" y="28" class="lg">AlloyDB (Row)</text>')
    parts.append(f'  <rect x="332" y="18" width="11" height="11" rx="2.5" fill="{C_INK}"/>')
    parts.append('  <text x="349" y="28" class="lg">AlloyDB (Columnar)</text>')

    parts.append(f'  <rect x="32" y="42" width="896" height="324" rx="14" fill="{C_SURF}"/>')

    all_ms = [
        d.get("queries", {}).get(q, {}).get("exec_ms_median", 0)
        for q in q_order
        for d in (olap_csql, olap_arow, olap_acol)
    ]
    max_ms = max(all_ms) * 1.15 if all_ms else 1000

    lx, bx, bmax = 54, 232, 520
    row_h, sy = 60, 60

    for idx, q in enumerate(q_order):
        ry = sy + idx * row_h
        if idx > 0:
            parts.append(f'  <line x1="54" y1="{ry - 6}" x2="906" y2="{ry - 6}" stroke="{C_GRID}" stroke-width="1"/>')
        parts.append(f'  <text x="{lx}" y="{ry + 28}" class="ptitle" style="font-size:12.5px">{e(labels[q])}</text>')

        vc = olap_csql.get("queries", {}).get(q, {}).get("exec_ms_median", 0)
        vr = olap_arow.get("queries", {}).get(q, {}).get("exec_ms_median", 0)
        va = olap_acol.get("queries", {}).get(q, {}).get("exec_ms_median", 0)

        bars = [(vc, C_LIGHT, False), (vr, C_MID, False), (va, C_INK, True)]
        bh, bgap = 12, 4
        for bi, (val, fill, is_col) in enumerate(bars):
            by = ry + 4 + bi * (bh + bgap)
            bw = max(4.0, (val / max_ms) * bmax)
            parts.append(f'  <rect x="{bx}" y="{by}" width="{bw:.1f}" height="{bh}" rx="3.5" fill="{fill}"/>')
            sp = f" ({vc/val:.1f}x)" if (is_col and val > 0 and vc > 0 and q != "Q5_point_lookup") else ""
            fv = f"{val:.2f} ms" if val < 10 else f"{val:,.0f} ms"
            cls = "v" if is_col else "vm"
            parts.append(f'  <text x="{bx + bw + 8:.1f}" y="{by + 10:.1f}" class="{cls}">{fv}{sp}</text>')

    parts.append("</svg>\n")
    (out_dir / f"olap-latency-{lang}.svg").write_text("\n".join(parts), encoding="utf-8")


def plot_htap_impact(htap_csql: dict, htap_alloy: dict, out_dir: Path, lang: str, rounded: bool = False):
    if not htap_csql or not htap_alloy:
        return

    p1 = "OLTP TPS (32 clients)"
    p2 = "Concurrent OLAP Median (ms)" if lang == "en" else "동시 OLAP 중앙 지연 (ms)"
    l_only = "OLTP only" if lang == "en" else "OLTP 단독"
    l_conc = "OLTP + OLAP"

    w, h = 960, 286
    parts = [svg_head(w, h, "HTAP Impact", rounded)]

    # Legend
    parts.append(f'  <rect x="32" y="18" width="11" height="11" rx="2.5" fill="{C_LIGHT}"/>')
    parts.append(f'  <text x="49" y="28" class="lg">{l_only}</text>')
    parts.append(f'  <rect x="148" y="18" width="11" height="11" rx="2.5" fill="{C_INK}"/>')
    parts.append(f'  <text x="165" y="28" class="lg">{l_conc}</text>')

    # Left panel: OLTP TPS
    px, py, pw, ph = 32, 42, 438, 224
    parts.append(f'  <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14" fill="{C_SURF}"/>')
    parts.append(f'  <text x="{px + 20}" y="{py + 28}" class="ptitle">{p1}</text>')

    c_only = htap_csql.get("oltp_only", {}).get("tps") or 0
    c_conc = htap_csql.get("oltp_concurrent", {}).get("tps") or 0
    a_only = htap_alloy.get("oltp_only", {}).get("tps") or 0
    a_conc = htap_alloy.get("oltp_concurrent", {}).get("tps") or 0
    c_drop = htap_csql.get("oltp_tps_drop_pct") or 0
    a_drop = htap_alloy.get("oltp_tps_drop_pct") or 0

    max_tps = max(c_only, c_conc, a_only, a_conc, 1) * 1.25
    cx, cy, cw, ch = px + 44, py + 52, pw - 88, 120
    for i in range(4):
        yy = cy + ch - (i / 3) * ch
        parts.append(f'  <line x1="{cx}" y1="{yy:.1f}" x2="{cx + cw}" y2="{yy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')

    bw, gap = 36, 12
    for idx, (name, v1, v2, dr) in enumerate([("Cloud SQL", c_only, c_conc, c_drop), ("AlloyDB", a_only, a_conc, a_drop)]):
        gx = cx + (idx + 0.5) * (cw / 2)
        h1, h2 = (v1 / max_tps) * ch, (v2 / max_tps) * ch
        x1, x2 = gx - bw - gap / 2, gx + gap / 2
        parts.append(f'  <rect x="{x1:.1f}" y="{cy + ch - h1:.1f}" width="{bw}" height="{h1:.1f}" rx="4.5" fill="{C_LIGHT}"/>')
        parts.append(f'  <text x="{x1 + bw/2:.1f}" y="{cy + ch - h1 - 6:.1f}" text-anchor="middle" class="vm">{v1:,.0f}</text>')
        parts.append(f'  <rect x="{x2:.1f}" y="{cy + ch - h2:.1f}" width="{bw}" height="{h2:.1f}" rx="4.5" fill="{C_INK}"/>')
        parts.append(f'  <text x="{x2 + bw/2:.1f}" y="{cy + ch - h2 - 6:.1f}" text-anchor="middle" class="v">{v2:,.0f}</text>')
        parts.append(f'  <text x="{gx:.1f}" y="{cy + ch + 18:.1f}" text-anchor="middle" class="lg">{name}</text>')
        parts.append(f'  <text x="{gx:.1f}" y="{cy + ch + 34:.1f}" text-anchor="middle" class="tk">(-{abs(dr):.1f}%)</text>')

    # Right panel: Concurrent OLAP latency
    p2x, p2y, p2w, p2h = 490, 42, 438, 224
    parts.append(f'  <rect x="{p2x}" y="{p2y}" width="{p2w}" height="{p2h}" rx="14" fill="{C_SURF}"/>')
    parts.append(f'  <text x="{p2x + 20}" y="{p2y + 28}" class="ptitle">{p2}</text>')

    c_olap = htap_csql.get("olap_median_ms") or 0
    a_olap = htap_alloy.get("olap_median_ms") or 0
    c_cnt = htap_csql.get("olap_queries_completed") or 0
    a_cnt = htap_alloy.get("olap_queries_completed") or 0
    max_lat = max(c_olap, a_olap, 1) * 1.28

    bx, bmax = p2x + 24, p2w - 132
    for ridx, (name, lat, fill, cls) in enumerate([
        (f"Cloud SQL ({c_cnt}q)", c_olap, C_LIGHT, "vm"),
        (f"AlloyDB ({a_cnt}q)", a_olap, C_INK, "v"),
    ]):
        ry = p2y + 68 + ridx * 74
        parts.append(f'  <text x="{bx}" y="{ry}" class="lg">{name}</text>')
        bar_w = max(8.0, (lat / max_lat) * bmax)
        parts.append(f'  <rect x="{bx}" y="{ry + 10}" width="{bar_w:.1f}" height="24" rx="5" fill="{fill}"/>')
        sp = f" ({c_olap/lat:.1f}x)" if (ridx == 1 and lat > 0) else ""
        parts.append(f'  <text x="{bx + bar_w + 8:.1f}" y="{ry + 26}" class="{cls}">{lat:,.0f} ms{sp}</text>')

    parts.append("</svg>\n")
    (out_dir / f"htap-impact-{lang}.svg").write_text("\n".join(parts), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results-dir", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--rounded", action="store_true")
    args = parser.parse_args()

    res, out = Path(args.results_dir), Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    oltp = json.loads((res / "oltp_summary.json").read_text(encoding="utf-8"))
    olap_csql = json.loads((res / "olap_cloudsql_pg16.json").read_text(encoding="utf-8"))
    olap_arow = json.loads((res / "olap_alloydb_row.json").read_text(encoding="utf-8"))
    olap_acol = json.loads((res / "olap_alloydb_columnar.json").read_text(encoding="utf-8"))
    htap_csql = json.loads((res / "htap_cloudsql_pg16.json").read_text(encoding="utf-8"))
    htap_alloy = json.loads((res / "htap_alloydb_columnar.json").read_text(encoding="utf-8"))

    for lang in ("ko", "en"):
        plot_oltp_scaling(oltp, out, lang, args.rounded)
        plot_write_stability(oltp, out, lang, args.rounded)
        plot_olap_comparison(olap_csql, olap_arow, olap_acol, out, lang, args.rounded)
        plot_htap_impact(htap_csql, htap_alloy, out, lang, args.rounded)

    print(f"Generated 8 minimal benchmark SVGs in {out} (rounded={args.rounded})")


if __name__ == "__main__":
    main()

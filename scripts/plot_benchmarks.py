#!/usr/bin/env python3
"""
Generate minimal monochrome benchmark SVG charts matching the blog.sungmin.me aesthetic.
Soft rounded canvas, crisp inner plot cards, tabular Roboto Mono values, clean legends,
zero clutter. Outputs paired Light and Dark SVGs from measured JSON results.
"""

import argparse
import html
import json
from pathlib import Path

FONT_SANS = "'Plus Jakarta Sans', 'Pretendard', -apple-system, BlinkMacSystemFont, 'Apple SD Gothic Neo', sans-serif"
FONT_MONO = "'Roboto Mono', ui-monospace, SFMono-Regular, Menlo, monospace"


def palette(theme: str) -> dict:
    if theme == "dark":
        return {
            "canvas": "#0d0d0d",
            "canvas_stroke": "#262626",
            "panel": "#161616",
            "panel_stroke": "#27272a",
            "grid": "#262626",
            "ink": "#ffffff",
            "mid": "#a1a1aa",
            "light": "#3f3f46",
            "sub": "#a1a1aa",
            "muted": "#71717a",
            "area_opacity": "0.10",
        }
    return {
        "canvas": "#f4f4f4",
        "canvas_stroke": "none",
        "panel": "#ffffff",
        "panel_stroke": "#e5e7eb",
        "grid": "#eceef2",
        "ink": "#101216",
        "mid": "#71717a",
        "light": "#d4d4d8",
        "sub": "#52525b",
        "muted": "#71717a",
        "area_opacity": "0.06",
    }


def e(s: str) -> str:
    return html.escape(str(s), quote=False)


def svg_head(w: int, h: int, aria: str, p: dict) -> str:
    dw = 780
    dh = int(round(h * (dw / w)))
    bg = (
        f'  <rect width="{w}" height="{h}" rx="20" fill="{p["canvas"]}"/>\n'
        if p["canvas_stroke"] == "none"
        else f'  <rect x="0.75" y="0.75" width="{w - 1.5}" height="{h - 1.5}" rx="20" fill="{p["canvas"]}" stroke="{p["canvas_stroke"]}" stroke-width="1.5"/>\n'
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{dw}" height="{dh}" viewBox="0 0 {w} {h}" role="img" aria-label="{e(aria)}">
  <defs>
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600&amp;family=Roboto+Mono:wght@400;500;600&amp;display=swap');
      .ptitle {{ font: 600 14px {FONT_SANS}; fill: {p['ink']}; }}
      .ax {{ font: 500 11.5px {FONT_MONO}; fill: {p['sub']}; }}
      .tk {{ font: 400 11px {FONT_MONO}; fill: {p['muted']}; }}
      .v {{ font: 600 10.2px {FONT_MONO}; fill: {p['ink']}; }}
      .vm {{ font: 500 10.2px {FONT_MONO}; fill: {p['sub']}; }}
      .lg {{ font: 500 12.5px {FONT_SANS}; fill: {p['ink']}; }}
      .nt {{ font: 400 11.5px {FONT_SANS}; fill: {p['sub']}; }}
    </style>
  </defs>
{bg}"""


def plot_oltp_scaling(oltp: dict, out_dir: Path, theme: str):
    p = palette(theme)
    clients = ["16", "32", "64", "128"]
    alloy = oltp.get("alloydb_pg16", {})
    csql = oltp.get("cloudsql_pg16", {})
    rw_a = [alloy.get("rw", {}).get(c, {}).get("tps") or 0 for c in clients]
    rw_c = [csql.get("rw", {}).get(c, {}).get("tps") or 0 for c in clients]
    ro_a = [alloy.get("ro", {}).get(c, {}).get("tps") or 0 for c in clients]
    ro_c = [csql.get("ro", {}).get(c, {}).get("tps") or 0 for c in clients]

    w, h = 920, 356
    parts = [svg_head(w, h, "OLTP Concurrency Scaling", p)]

    # Compact legend
    parts.append(f'  <rect x="34" y="22" width="11" height="11" rx="3" fill="{p["ink"]}"/>')
    parts.append('  <text x="52" y="32" class="lg">AlloyDB PG 16</text>')
    parts.append(f'  <rect x="176" y="22" width="11" height="11" rx="3" fill="{p["light"]}"/>')
    parts.append('  <text x="194" y="32" class="lg">Cloud SQL PG 16</text>')

    def panel(px, py, pw, ph, title, va_list, vc_list):
        parts.append(
            f'  <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14" fill="{p["panel"]}" stroke="{p["panel_stroke"]}" stroke-width="1"/>'
        )
        parts.append(f'  <text x="{px + 22}" y="{py + 30}" class="ptitle">{title}</text>')

        cx, cy, cw, ch = px + 58, py + 52, pw - 78, ph - 98
        max_v = max(max(va_list), max(vc_list), 1) * 1.18
        step = max(1, int(max_v / 4))
        mag = 10 ** (len(str(step)) - 1)
        step = ((step + mag - 1) // mag) * mag
        ymax = step * 4

        for i in range(5):
            yv = step * i
            yy = cy + ch - (yv / ymax) * ch
            parts.append(
                f'  <line x1="{cx}" y1="{yy:.1f}" x2="{cx + cw}" y2="{yy:.1f}" stroke="{p["grid"]}" stroke-width="1"/>'
            )
            lbl = f"{yv/1000:.0f}k" if yv >= 10000 else f"{yv:,}"
            parts.append(f'  <text x="{cx - 10}" y="{yy + 3.5:.1f}" text-anchor="end" class="tk">{lbl}</text>')

        gw = cw / len(clients)
        bw, gap = 21, 14
        for idx, c in enumerate(clients):
            gx = cx + gw * idx + gw / 2
            va, vc = va_list[idx], vc_list[idx]
            ha, hc = (va / ymax) * ch, (vc / ymax) * ch
            xa, xc = gx - bw - gap / 2, gx + gap / 2

            parts.append(
                f'  <rect x="{xa:.1f}" y="{cy + ch - ha:.1f}" width="{bw}" height="{ha:.1f}" rx="4" fill="{p["ink"]}"/>'
            )
            la = f"{va/1000:.1f}k" if va >= 10000 else f"{va:,.0f}"
            parts.append(f'  <text x="{xa + bw/2 - 2:.1f}" y="{cy + ch - ha - 7:.1f}" text-anchor="middle" class="v">{la}</text>')

            parts.append(
                f'  <rect x="{xc:.1f}" y="{cy + ch - hc:.1f}" width="{bw}" height="{hc:.1f}" rx="4" fill="{p["light"]}"/>'
            )
            lc = f"{vc/1000:.1f}k" if vc >= 10000 else f"{vc:,.0f}"
            parts.append(f'  <text x="{xc + bw/2 + 2:.1f}" y="{cy + ch - hc - 7:.1f}" text-anchor="middle" class="vm">{lc}</text>')

            parts.append(f'  <text x="{gx:.1f}" y="{cy + ch + 20:.1f}" text-anchor="middle" class="ax">{c}</text>')

        parts.append(f'  <text x="{cx + cw/2:.1f}" y="{py + ph - 12}" text-anchor="middle" class="nt">Clients</text>')

    panel(34, 48, 418, 282, "Read-Write (TPS)", rw_a, rw_c)
    panel(468, 48, 418, 282, "Read-Only (TPS)", ro_a, ro_c)
    parts.append("</svg>\n")
    (out_dir / f"oltp-scaling_{theme}.svg").write_text("\n".join(parts), encoding="utf-8")


def plot_write_stability(oltp: dict, out_dir: Path, theme: str):
    p = palette(theme)
    sa = oltp.get("alloydb_pg16", {}).get("write_stress", {}).get("series", [])
    sc = oltp.get("cloudsql_pg16", {}).get("write_stress", {}).get("series", [])
    ca = oltp.get("alloydb_pg16", {}).get("write_stress", {})
    cc = oltp.get("cloudsql_pg16", {}).get("write_stress", {})
    if not sa and not sc:
        return

    w, h = 920, 304
    parts = [svg_head(w, h, "150s Sustained Write Stability", p)]

    parts.append(f'  <line x1="34" y1="27" x2="56" y2="27" stroke="{p["ink"]}" stroke-width="2.2" stroke-linecap="round"/>')
    parts.append(f'  <text x="64" y="32" class="lg">AlloyDB ({ca.get("tps", 0):,.0f} TPS)</text>')
    parts.append(f'  <line x1="252" y1="27" x2="274" y2="27" stroke="{p["mid"]}" stroke-width="1.8" stroke-dasharray="5 3" stroke-linecap="round"/>')
    parts.append(f'  <text x="282" y="32" class="lg" style="fill:{p["sub"]}">Cloud SQL ({cc.get("tps", 0):,.0f} TPS)</text>')

    parts.append(
        f'  <rect x="34" y="48" width="852" height="230" rx="14" fill="{p["panel"]}" stroke="{p["panel_stroke"]}" stroke-width="1"/>'
    )

    cx, cy, cw, ch = 100, 74, 760, 158
    all_tps = [pt["tps"] for pt in sa + sc]
    max_tps = max(all_tps) * 1.15 if all_tps else 1000
    step = max(1, int(max_tps / 4))
    mag = 10 ** (len(str(step)) - 1)
    step = ((step + mag - 1) // mag) * mag
    ymax = step * 4
    max_s = max([pt["sec"] for pt in sa + sc], default=150)

    for i in range(5):
        yv = step * i
        yy = cy + ch - (yv / ymax) * ch
        parts.append(f'  <line x1="{cx}" y1="{yy:.1f}" x2="{cx + cw}" y2="{yy:.1f}" stroke="{p["grid"]}" stroke-width="1"/>')
        parts.append(f'  <text x="{cx - 10}" y="{yy + 3.5:.1f}" text-anchor="end" class="tk">{yv:,}</text>')

    for sec_tick in range(0, int(max_s) + 1, 30):
        xx = cx + (sec_tick / max_s) * cw
        parts.append(f'  <text x="{xx:.1f}" y="{cy + ch + 20:.1f}" text-anchor="middle" class="tk">{sec_tick}s</text>')

    if sa:
        area = (
            f"{cx:.1f},{cy + ch:.1f} "
            + " ".join(f"{cx + (pt['sec']/max_s)*cw:.1f},{cy + ch - (pt['tps']/ymax)*ch:.1f}" for pt in sa)
            + f" {cx + (sa[-1]['sec']/max_s)*cw:.1f},{cy + ch:.1f}"
        )
        parts.append(f'  <polygon fill="{p["ink"]}" fill-opacity="{p["area_opacity"]}" points="{area}"/>')

    def pl(series, stroke, sw, dash=""):
        pts = " ".join(f"{cx + (pt['sec']/max_s)*cw:.1f},{cy + ch - (pt['tps']/ymax)*ch:.1f}" for pt in series)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        return f'  <polyline fill="none" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"{da} points="{pts}"/>'

    parts.append(pl(sc, p["mid"], 1.8, "5 3"))
    parts.append(pl(sa, p["ink"], 2.2))
    parts.append("</svg>\n")
    (out_dir / f"write-stability_{theme}.svg").write_text("\n".join(parts), encoding="utf-8")


def plot_olap_comparison(olap_csql: dict, olap_arow: dict, olap_acol: dict, out_dir: Path, theme: str):
    p = palette(theme)
    q_order = ["Q1_full_scan_agg", "Q2_date_range_agg", "Q3_star_join_3way", "Q4_wide_narrow_proj", "Q5_point_lookup"]
    labels = {
        "Q1_full_scan_agg": "Q1 Full Scan",
        "Q2_date_range_agg": "Q2 6-Month Filter",
        "Q3_star_join_3way": "Q3 3-Way Join",
        "Q4_wide_narrow_proj": "Q4 3-Col Scan",
        "Q5_point_lookup": "Q5 Point Lookup",
    }

    w, h = 920, 404
    parts = [svg_head(w, h, "OLAP Query Latency Comparison", p)]

    parts.append(f'  <rect x="34" y="22" width="11" height="11" rx="3" fill="{p["light"]}"/>')
    parts.append('  <text x="52" y="32" class="lg">Cloud SQL PG 16</text>')
    parts.append(f'  <rect x="196" y="22" width="11" height="11" rx="3" fill="{p["mid"]}"/>')
    parts.append('  <text x="214" y="32" class="lg">AlloyDB (Row)</text>')
    parts.append(f'  <rect x="340" y="22" width="11" height="11" rx="3" fill="{p["ink"]}"/>')
    parts.append('  <text x="358" y="32" class="lg">AlloyDB (Columnar)</text>')

    parts.append(
        f'  <rect x="34" y="48" width="852" height="330" rx="14" fill="{p["panel"]}" stroke="{p["panel_stroke"]}" stroke-width="1"/>'
    )

    all_ms = [
        d.get("queries", {}).get(q, {}).get("exec_ms_median", 0)
        for q in q_order
        for d in (olap_csql, olap_arow, olap_acol)
    ]
    max_ms = max(all_ms) * 1.15 if all_ms else 1000

    lx, bx, bmax = 56, 212, 510
    row_h, sy = 62, 66

    for idx, q in enumerate(q_order):
        ry = sy + idx * row_h
        if idx > 0:
            parts.append(f'  <line x1="56" y1="{ry - 7}" x2="864" y2="{ry - 7}" stroke="{p["grid"]}" stroke-width="1"/>')
        parts.append(f'  <text x="{lx}" y="{ry + 28}" class="ptitle" style="font-size:13px">{e(labels[q])}</text>')

        vc = olap_csql.get("queries", {}).get(q, {}).get("exec_ms_median", 0)
        vr = olap_arow.get("queries", {}).get(q, {}).get("exec_ms_median", 0)
        va = olap_acol.get("queries", {}).get(q, {}).get("exec_ms_median", 0)

        bars = [(vc, p["light"], False), (vr, p["mid"], False), (va, p["ink"], True)]
        bh, bgap = 12, 4
        for bi, (val, fill, is_col) in enumerate(bars):
            by = ry + 4 + bi * (bh + bgap)
            bw = max(4.0, (val / max_ms) * bmax)
            parts.append(f'  <rect x="{bx}" y="{by}" width="{bw:.1f}" height="{bh}" rx="3.5" fill="{fill}"/>')
            sp = f" ({vc/val:.2f}x)" if (is_col and val > 0 and vc > 0 and q != "Q5_point_lookup") else ""
            fv = f"{val:.3f} ms" if val < 10 else f"{val:,.0f} ms"
            cls = "v" if is_col else "vm"
            parts.append(f'  <text x="{bx + bw + 9:.1f}" y="{by + 10:.1f}" class="{cls}">{fv}{sp}</text>')

    parts.append("</svg>\n")
    (out_dir / f"olap-latency_{theme}.svg").write_text("\n".join(parts), encoding="utf-8")


def plot_htap_impact(htap_csql: dict, htap_alloy: dict, out_dir: Path, theme: str):
    if not htap_csql or not htap_alloy:
        return
    p = palette(theme)

    w, h = 920, 302
    parts = [svg_head(w, h, "Concurrent HTAP Interference", p)]

    parts.append(f'  <rect x="34" y="22" width="11" height="11" rx="3" fill="{p["light"]}"/>')
    parts.append('  <text x="52" y="32" class="lg">OLTP Only</text>')
    parts.append(f'  <rect x="150" y="22" width="11" height="11" rx="3" fill="{p["ink"]}"/>')
    parts.append('  <text x="168" y="32" class="lg">OLTP + OLAP</text>')

    # Left panel: OLTP TPS
    px, py, pw, ph = 34, 48, 418, 228
    parts.append(
        f'  <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14" fill="{p["panel"]}" stroke="{p["panel_stroke"]}" stroke-width="1"/>'
    )
    parts.append(f'  <text x="{px + 22}" y="{py + 30}" class="ptitle">OLTP TPS (32 Clients)</text>')

    c_only = htap_csql.get("oltp_only", {}).get("tps") or 0
    c_conc = htap_csql.get("oltp_concurrent", {}).get("tps") or 0
    a_only = htap_alloy.get("oltp_only", {}).get("tps") or 0
    a_conc = htap_alloy.get("oltp_concurrent", {}).get("tps") or 0
    c_drop = htap_csql.get("oltp_tps_drop_pct") or 0
    a_drop = htap_alloy.get("oltp_tps_drop_pct") or 0

    max_tps = max(c_only, c_conc, a_only, a_conc, 1) * 1.25
    cx, cy, cw, ch = px + 44, py + 54, pw - 88, 120
    for i in range(4):
        yy = cy + ch - (i / 3) * ch
        parts.append(f'  <line x1="{cx}" y1="{yy:.1f}" x2="{cx + cw}" y2="{yy:.1f}" stroke="{p["grid"]}" stroke-width="1"/>')

    bw, gap = 36, 12
    for idx, (name, v1, v2, dr) in enumerate([("Cloud SQL", c_only, c_conc, c_drop), ("AlloyDB", a_only, a_conc, a_drop)]):
        gx = cx + (idx + 0.5) * (cw / 2)
        h1, h2 = (v1 / max_tps) * ch, (v2 / max_tps) * ch
        x1, x2 = gx - bw - gap / 2, gx + gap / 2
        parts.append(f'  <rect x="{x1:.1f}" y="{cy + ch - h1:.1f}" width="{bw}" height="{h1:.1f}" rx="4.5" fill="{p["light"]}"/>')
        parts.append(f'  <text x="{x1 + bw/2:.1f}" y="{cy + ch - h1 - 7:.1f}" text-anchor="middle" class="vm">{v1:,.0f}</text>')
        parts.append(f'  <rect x="{x2:.1f}" y="{cy + ch - h2:.1f}" width="{bw}" height="{h2:.1f}" rx="4.5" fill="{p["ink"]}"/>')
        parts.append(f'  <text x="{x2 + bw/2:.1f}" y="{cy + ch - h2 - 7:.1f}" text-anchor="middle" class="v">{v2:,.0f}</text>')
        parts.append(f'  <text x="{gx:.1f}" y="{cy + ch + 20:.1f}" text-anchor="middle" class="lg">{name}</text>')
        parts.append(f'  <text x="{gx:.1f}" y="{cy + ch + 36:.1f}" text-anchor="middle" class="tk">-{abs(dr):.1f}%</text>')

    # Right panel: Concurrent OLAP latency
    p2x, p2y, p2w, p2h = 468, 48, 418, 228
    parts.append(
        f'  <rect x="{p2x}" y="{p2y}" width="{p2w}" height="{p2h}" rx="14" fill="{p["panel"]}" stroke="{p["panel_stroke"]}" stroke-width="1"/>'
    )
    parts.append(f'  <text x="{p2x + 22}" y="{p2y + 30}" class="ptitle">Concurrent OLAP Median (ms)</text>')

    c_olap = htap_csql.get("olap_median_ms") or 0
    a_olap = htap_alloy.get("olap_median_ms") or 0
    c_cnt = htap_csql.get("olap_queries_completed") or 0
    a_cnt = htap_alloy.get("olap_queries_completed") or 0
    max_lat = max(c_olap, a_olap, 1) * 1.32

    bx, bmax = p2x + 24, p2w - 146
    for ridx, (name, lat, fill, cls) in enumerate([
        (f"Cloud SQL ({c_cnt} runs)", c_olap, p["light"], "vm"),
        (f"AlloyDB ({a_cnt} runs)", a_olap, p["ink"], "v"),
    ]):
        ry = p2y + 72 + ridx * 74
        parts.append(f'  <text x="{bx}" y="{ry}" class="lg">{name}</text>')
        bar_w = max(8.0, (lat / max_lat) * bmax)
        parts.append(f'  <rect x="{bx}" y="{ry + 11}" width="{bar_w:.1f}" height="24" rx="5" fill="{fill}"/>')
        sp = f" ({c_olap/lat:.2f}x)" if (ridx == 1 and lat > 0) else ""
        parts.append(f'  <text x="{bx + bar_w + 9:.1f}" y="{ry + 27}" class="{cls}">{lat:,.0f} ms{sp}</text>')

    parts.append("</svg>\n")
    (out_dir / f"htap-impact_{theme}.svg").write_text("\n".join(parts), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results-dir", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--themes", nargs="+", default=["light", "dark"], choices=["light", "dark"])
    args = parser.parse_args()

    res, out = Path(args.results_dir), Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    oltp = json.loads((res / "oltp_summary.json").read_text(encoding="utf-8"))
    olap_csql = json.loads((res / "olap_cloudsql_pg16.json").read_text(encoding="utf-8"))
    olap_arow = json.loads((res / "olap_alloydb_row.json").read_text(encoding="utf-8"))
    olap_acol = json.loads((res / "olap_alloydb_columnar.json").read_text(encoding="utf-8"))
    htap_csql = json.loads((res / "htap_cloudsql_pg16.json").read_text(encoding="utf-8"))
    htap_alloy = json.loads((res / "htap_alloydb_columnar.json").read_text(encoding="utf-8"))

    for theme in args.themes:
        plot_oltp_scaling(oltp, out, theme)
        plot_write_stability(oltp, out, theme)
        plot_olap_comparison(olap_csql, olap_arow, olap_acol, out, theme)
        plot_htap_impact(htap_csql, htap_alloy, out, theme)

    print(f"Generated {4 * len(args.themes)} minimal benchmark SVGs in {out}")


if __name__ == "__main__":
    main()

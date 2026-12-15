#!/usr/bin/env python3
"""
Generate minimal monochrome 3-way benchmark SVG charts matching the blog.sungmin.me aesthetic.
Supports Vanilla PostgreSQL 16 (GCE), Cloud SQL for PostgreSQL 16, and AlloyDB for PostgreSQL 16
(Row and Columnar modes). Outputs paired Light and Dark SVGs from measured JSON results.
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
            "mid_dark": "#a1a1aa",
            "mid": "#71717a",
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
        "mid_dark": "#52525b",
        "mid": "#9ca3af",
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
      .tk {{ font: 400 10.5px {FONT_MONO}; fill: {p['muted']}; }}
      .v {{ font: 600 9.6px {FONT_MONO}; fill: {p['ink']}; }}
      .vm {{ font: 500 9.6px {FONT_MONO}; fill: {p['sub']}; }}
      .lg {{ font: 500 12.5px {FONT_SANS}; fill: {p['ink']}; }}
      .nt {{ font: 400 11.5px {FONT_SANS}; fill: {p['sub']}; }}
    </style>
  </defs>
{bg}"""


def plot_oltp_scaling(oltp: dict, out_dir: Path, theme: str):
    p = palette(theme)
    clients = ["16", "32", "64", "128"]
    has_vanilla = "vanilla_pg16" in oltp
    van = oltp.get("vanilla_pg16", {})
    csql = oltp.get("cloudsql_pg16", {})
    alloy = oltp.get("alloydb_pg16", {})

    series_defs = []
    if has_vanilla:
        series_defs.append(("Vanilla PG 16", van, p["light"], False))
        series_defs.append(("Cloud SQL PG 16", csql, p["mid"], False))
    else:
        series_defs.append(("Cloud SQL PG 16", csql, p["light"], False))
    series_defs.append(("AlloyDB PG 16", alloy, p["ink"], True))

    w, h = 960, 368
    parts = [svg_head(w, h, "OLTP Concurrency Scaling", p)]

    # Compact legend
    lx = 34
    for name, _, fill, _ in series_defs:
        parts.append(f'  <rect x="{lx}" y="22" width="11" height="11" rx="3" fill="{fill}"/>')
        parts.append(f'  <text x="{lx + 18}" y="32" class="lg">{e(name)}</text>')
        lx += 162

    def panel(px, py, pw, ph, title, mode_key):
        parts.append(
            f'  <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14" fill="{p["panel"]}" stroke="{p["panel_stroke"]}" stroke-width="1"/>'
        )
        parts.append(f'  <text x="{px + 22}" y="{py + 30}" class="ptitle">{title}</text>')

        cx, cy, cw, ch = px + 56, py + 52, pw - 74, ph - 98
        all_vals = [
            src.get(mode_key, {}).get(c, {}).get("tps") or 0
            for _, src, _, _ in series_defs
            for c in clients
        ]
        max_v = max(max(all_vals, default=1), 1) * 1.22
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
            parts.append(f'  <text x="{cx - 9}" y="{yy + 3.5:.1f}" text-anchor="end" class="tk">{lbl}</text>')

        n_s = len(series_defs)
        gw = cw / len(clients)
        bw = 16 if n_s == 3 else 21
        gap = 6 if n_s == 3 else 14
        tot_w = n_s * bw + (n_s - 1) * gap

        for idx, c in enumerate(clients):
            gx = cx + gw * idx + gw / 2
            x0 = gx - tot_w / 2
            for si, (_, src, fill, is_primary) in enumerate(series_defs):
                val = src.get(mode_key, {}).get(c, {}).get("tps") or 0
                bh = (val / ymax) * ch
                bx = x0 + si * (bw + gap)
                parts.append(
                    f'  <rect x="{bx:.1f}" y="{cy + ch - bh:.1f}" width="{bw}" height="{bh:.1f}" rx="3.5" fill="{fill}"/>'
                )
                if is_primary or n_s == 2:
                    lv = f"{val/1000:.1f}k" if val >= 10000 else f"{val:,.0f}"
                    cls = "v" if is_primary else "vm"
                    parts.append(
                        f'  <text x="{bx + bw/2:.1f}" y="{cy + ch - bh - 6:.1f}" text-anchor="middle" class="{cls}">{lv}</text>'
                    )
            parts.append(f'  <text x="{gx:.1f}" y="{cy + ch + 20:.1f}" text-anchor="middle" class="ax">{c}</text>')

        parts.append(f'  <text x="{cx + cw/2:.1f}" y="{py + ph - 12}" text-anchor="middle" class="nt">Clients</text>')

    panel(34, 48, 438, 294, "Read-Write (TPS)", "rw")
    panel(488, 48, 438, 294, "Read-Only (TPS)", "ro")
    parts.append("</svg>\n")
    (out_dir / f"oltp-scaling_{theme}.svg").write_text("\n".join(parts), encoding="utf-8")


def plot_write_stability(oltp: dict, out_dir: Path, theme: str):
    p = palette(theme)
    sv = oltp.get("vanilla_pg16", {}).get("write_stress", {}).get("series", [])
    sc = oltp.get("cloudsql_pg16", {}).get("write_stress", {}).get("series", [])
    sa = oltp.get("alloydb_pg16", {}).get("write_stress", {}).get("series", [])
    cv = oltp.get("vanilla_pg16", {}).get("write_stress", {})
    cc = oltp.get("cloudsql_pg16", {}).get("write_stress", {})
    ca = oltp.get("alloydb_pg16", {}).get("write_stress", {})
    if not sa and not sc:
        return

    w, h = 960, 316
    parts = [svg_head(w, h, "150s Sustained Write Stability", p)]

    lx = 34
    parts.append(f'  <line x1="{lx}" y1="27" x2="{lx + 22}" y2="27" stroke="{p["ink"]}" stroke-width="2.2" stroke-linecap="round"/>')
    parts.append(f'  <text x="{lx + 30}" y="32" class="lg">AlloyDB ({ca.get("tps", 0):,.0f} TPS)</text>')
    lx += 228

    parts.append(f'  <line x1="{lx}" y1="27" x2="{lx + 22}" y2="27" stroke="{p["mid_dark"]}" stroke-width="1.8" stroke-dasharray="6 3" stroke-linecap="round"/>')
    parts.append(f'  <text x="{lx + 30}" y="32" class="lg" style="fill:{p["sub"]}">Cloud SQL ({cc.get("tps", 0):,.0f} TPS)</text>')
    lx += 242

    if sv:
        parts.append(f'  <line x1="{lx}" y1="27" x2="{lx + 22}" y2="27" stroke="{p["mid"]}" stroke-width="1.6" stroke-dasharray="2 3" stroke-linecap="round"/>')
        parts.append(f'  <text x="{lx + 30}" y="32" class="lg" style="fill:{p["muted"]}">Vanilla PG 16 ({cv.get("tps", 0):,.0f} TPS)</text>')

    parts.append(
        f'  <rect x="34" y="48" width="892" height="242" rx="14" fill="{p["panel"]}" stroke="{p["panel_stroke"]}" stroke-width="1"/>'
    )

    cx, cy, cw, ch = 100, 74, 800, 170
    all_pts = sa + sc + sv
    all_tps = [pt["tps"] for pt in all_pts]
    max_tps = max(all_tps) * 1.15 if all_tps else 1000
    step = max(1, int(max_tps / 4))
    mag = 10 ** (len(str(step)) - 1)
    step = ((step + mag - 1) // mag) * mag
    ymax = step * 4
    max_s = max([pt["sec"] for pt in all_pts], default=150)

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

    if sv:
        parts.append(pl(sv, p["mid"], 1.5, "2 3"))
    parts.append(pl(sc, p["mid_dark"], 1.8, "6 3"))
    parts.append(pl(sa, p["ink"], 2.2))
    parts.append("</svg>\n")
    (out_dir / f"write-stability_{theme}.svg").write_text("\n".join(parts), encoding="utf-8")


def plot_olap_comparison(olap_van: dict | None, olap_csql: dict, olap_arow: dict, olap_acol: dict, out_dir: Path, theme: str):
    p = palette(theme)
    q_order = ["Q1_full_scan_agg", "Q2_date_range_agg", "Q3_star_join_3way", "Q4_wide_narrow_proj", "Q5_point_lookup"]
    labels = {
        "Q1_full_scan_agg": "Q1 Full Scan",
        "Q2_date_range_agg": "Q2 6-Month Filter",
        "Q3_star_join_3way": "Q3 3-Way Join",
        "Q4_wide_narrow_proj": "Q4 3-Col Scan",
        "Q5_point_lookup": "Q5 Point Lookup",
    }

    series = []
    if olap_van:
        series.append(("Vanilla PG 16", olap_van, p["light"], False))
        series.append(("Cloud SQL PG 16", olap_csql, p["mid"], False))
        series.append(("AlloyDB (Row)", olap_arow, p["mid_dark"], False))
        series.append(("AlloyDB (Columnar)", olap_acol, p["ink"], True))
    else:
        series.append(("Cloud SQL PG 16", olap_csql, p["light"], False))
        series.append(("AlloyDB (Row)", olap_arow, p["mid"], False))
        series.append(("AlloyDB (Columnar)", olap_acol, p["ink"], True))

    n_s = len(series)
    row_h = 74 if n_s == 4 else 62
    w, h = 960, 86 + row_h * len(q_order)
    parts = [svg_head(w, h, "OLAP Query Latency Comparison", p)]

    lx = 34
    for name, _, fill, _ in series:
        parts.append(f'  <rect x="{lx}" y="22" width="11" height="11" rx="3" fill="{fill}"/>')
        parts.append(f'  <text x="{lx + 18}" y="32" class="lg">{e(name)}</text>')
        lx += 158 if len(name) < 16 else 182

    parts.append(
        f'  <rect x="34" y="48" width="892" height="{h - 70}" rx="14" fill="{p["panel"]}" stroke="{p["panel_stroke"]}" stroke-width="1"/>'
    )

    all_ms = [
        src.get("queries", {}).get(q, {}).get("exec_ms_median", 0)
        for q in q_order
        for _, src, _, _ in series
    ]
    max_ms = max(all_ms) * 1.15 if all_ms else 1000

    lx_lbl, bx, bmax = 56, 210, 520
    sy = 64

    for idx, q in enumerate(q_order):
        ry = sy + idx * row_h
        if idx > 0:
            parts.append(f'  <line x1="56" y1="{ry - 7}" x2="904" y2="{ry - 7}" stroke="{p["grid"]}" stroke-width="1"/>')
        parts.append(f'  <text x="{lx_lbl}" y="{ry + row_h / 2 - 2:.1f}" class="ptitle" style="font-size:13px">{e(labels[q])}</text>')

        base_ms = (olap_van or olap_csql).get("queries", {}).get(q, {}).get("exec_ms_median", 0)
        bh, bgap = (11, 3.5) if n_s == 4 else (12, 4)
        for bi, (_, src, fill, is_col) in enumerate(series):
            val = src.get("queries", {}).get(q, {}).get("exec_ms_median", 0)
            by = ry + 3 + bi * (bh + bgap)
            bw = max(4.0, (val / max_ms) * bmax)
            parts.append(f'  <rect x="{bx}" y="{by:.1f}" width="{bw:.1f}" height="{bh}" rx="3.2" fill="{fill}"/>')
            fv = f"{val:.3f} ms" if val < 10 else f"{val:,.0f} ms"
            cls = "v" if is_col else "vm"
            parts.append(f'  <text x="{bx + bw + 8:.1f}" y="{by + bh - 1.5:.1f}" class="{cls}">{fv}</text>')

    parts.append("</svg>\n")
    (out_dir / f"olap-latency_{theme}.svg").write_text("\n".join(parts), encoding="utf-8")


def plot_htap_impact(htap_van: dict | None, htap_csql: dict, htap_alloy: dict, out_dir: Path, theme: str):
    if not htap_csql or not htap_alloy:
        return
    p = palette(theme)

    engines = []
    if htap_van:
        engines.append(("Vanilla PG 16", htap_van, p["light"], "vm"))
        engines.append(("Cloud SQL", htap_csql, p["mid"], "vm"))
        engines.append(("AlloyDB", htap_alloy, p["ink"], "v"))
    else:
        engines.append(("Cloud SQL", htap_csql, p["light"], "vm"))
        engines.append(("AlloyDB", htap_alloy, p["ink"], "v"))

    w, h = 960, 324 if htap_van else 302
    parts = [svg_head(w, h, "Concurrent HTAP Interference", p)]

    parts.append(f'  <rect x="34" y="22" width="11" height="11" rx="3" fill="{p["light"]}"/>')
    parts.append('  <text x="52" y="32" class="lg">OLTP Only</text>')
    parts.append(f'  <rect x="150" y="22" width="11" height="11" rx="3" fill="{p["ink"]}"/>')
    parts.append('  <text x="168" y="32" class="lg">OLTP + OLAP</text>')

    # Left panel: OLTP TPS
    px, py, pw, ph = 34, 48, 438, h - 70
    parts.append(
        f'  <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14" fill="{p["panel"]}" stroke="{p["panel_stroke"]}" stroke-width="1"/>'
    )
    parts.append(f'  <text x="{px + 22}" y="{py + 30}" class="ptitle">OLTP TPS (32 Clients)</text>')

    vals = [
        v
        for _, d, _, _ in engines
        for v in (d.get("oltp_only", {}).get("tps") or 0, d.get("oltp_concurrent", {}).get("tps") or 0)
    ]
    max_tps = max(vals + [1]) * 1.28
    cx, cy, cw, ch = px + 30, py + 54, pw - 60, ph - 118
    for i in range(4):
        yy = cy + ch - (i / 3) * ch
        parts.append(f'  <line x1="{cx}" y1="{yy:.1f}" x2="{cx + cw}" y2="{yy:.1f}" stroke="{p["grid"]}" stroke-width="1"/>')

    bw, gap = (26, 8) if len(engines) == 3 else (36, 12)
    for idx, (name, d, _, _) in enumerate(engines):
        v1 = d.get("oltp_only", {}).get("tps") or 0
        v2 = d.get("oltp_concurrent", {}).get("tps") or 0
        dr = d.get("oltp_tps_drop_pct") or 0
        gx = cx + (idx + 0.5) * (cw / len(engines))
        h1, h2 = (v1 / max_tps) * ch, (v2 / max_tps) * ch
        x1, x2 = gx - bw - gap / 2, gx + gap / 2
        parts.append(f'  <rect x="{x1:.1f}" y="{cy + ch - h1:.1f}" width="{bw}" height="{h1:.1f}" rx="4" fill="{p["light"]}"/>')
        parts.append(f'  <text x="{x1 + bw/2:.1f}" y="{cy + ch - h1 - 6:.1f}" text-anchor="middle" class="vm">{v1:,.0f}</text>')
        parts.append(f'  <rect x="{x2:.1f}" y="{cy + ch - h2:.1f}" width="{bw}" height="{h2:.1f}" rx="4" fill="{p["ink"]}"/>')
        parts.append(f'  <text x="{x2 + bw/2:.1f}" y="{cy + ch - h2 - 6:.1f}" text-anchor="middle" class="v">{v2:,.0f}</text>')
        parts.append(f'  <text x="{gx:.1f}" y="{cy + ch + 20:.1f}" text-anchor="middle" class="lg" style="font-size:11.5px">{e(name)}</text>')
        parts.append(f'  <text x="{gx:.1f}" y="{cy + ch + 36:.1f}" text-anchor="middle" class="tk">-{abs(dr):.1f}%</text>')

    # Right panel: Concurrent OLAP latency
    p2x, p2y, p2w, p2h = 488, 48, 438, h - 70
    parts.append(
        f'  <rect x="{p2x}" y="{p2y}" width="{p2w}" height="{p2h}" rx="14" fill="{p["panel"]}" stroke="{p["panel_stroke"]}" stroke-width="1"/>'
    )
    parts.append(f'  <text x="{p2x + 22}" y="{p2y + 30}" class="ptitle">Concurrent OLAP Median (ms)</text>')

    lats = [d.get("olap_median_ms") or 0 for _, d, _, _ in engines]
    max_lat = max(lats + [1]) * 1.34
    ref_lat = lats[0] if lats else 0

    bx, bmax = p2x + 24, p2w - 152
    step_y = 62 if len(engines) == 3 else 74
    start_y = p2y + 64 if len(engines) == 3 else p2y + 72
    for ridx, (name, d, fill, cls) in enumerate(engines):
        lat = d.get("olap_median_ms") or 0
        cnt = d.get("olap_queries_completed") or 0
        ry = start_y + ridx * step_y
        parts.append(f'  <text x="{bx}" y="{ry}" class="lg" style="font-size:12px">{e(name)} ({cnt} runs)</text>')
        bar_w = max(8.0, (lat / max_lat) * bmax)
        parts.append(f'  <rect x="{bx}" y="{ry + 9}" width="{bar_w:.1f}" height="20" rx="4.5" fill="{fill}"/>')
        parts.append(f'  <text x="{bx + bar_w + 8:.1f}" y="{ry + 23}" class="{cls}">{lat:,.0f} ms</text>')

    parts.append("</svg>\n")
    (out_dir / f"htap-impact_{theme}.svg").write_text("\n".join(parts), encoding="utf-8")


def plot_wal_amplification(oltp: dict, out_dir: Path, theme: str):
    p = palette(theme)
    engines = [
        ("Vanilla PG 16", "vanilla_pg16", p["light"], "vm"),
        ("Cloud SQL PG 16", "cloudsql_pg16", p["mid"], "vm"),
        ("AlloyDB PG 16", "alloydb_pg16", p["ink"], "v"),
    ]
    rows = []
    for label, key, fill, cls in engines:
        tel = oltp.get(key, {}).get("write_stress_telemetry", {})
        wd = tel.get("wal_delta", {})
        bd = tel.get("bgwriter_delta", {})
        if not wd:
            continue
        rows.append((label, wd, bd, fill, cls))
    if len(rows) < 2:
        return

    w, h = 960, 326
    parts = [svg_head(w, h, "WAL Amplification and Checkpoint Telemetry", p)]

    # Compact legend matching theme
    lx = 34
    for label, _, _, fill, _ in rows:
        parts.append(f'  <rect x="{lx}" y="22" width="11" height="11" rx="3" fill="{fill}"/>')
        parts.append(f'  <text x="{lx + 18}" y="32" class="lg">{e(label)}</text>')
        lx += 164

    # Left panel: WAL Bytes per Transaction
    p1x, p1y, p1w, p1h = 34, 48, 438, 254
    parts.append(
        f'  <rect x="{p1x}" y="{p1y}" width="{p1w}" height="{p1h}" rx="14" fill="{p["panel"]}" stroke="{p["panel_stroke"]}" stroke-width="1"/>'
    )
    parts.append(f'  <text x="{p1x + 22}" y="{p1y + 30}" class="ptitle">WAL Volume per Transaction (Bytes)</text>')

    bpt_vals = [wd.get("wal_bytes_per_tx") or 0 for _, wd, _, _, _ in rows]
    max_bpt = max(bpt_vals + [1]) * 1.38
    bx1, bmax1 = p1x + 24, p1w - 156
    for idx, (label, wd, _, fill, cls) in enumerate(rows):
        bpt = wd.get("wal_bytes_per_tx") or 0
        tot_gb = (wd.get("wal_bytes") or 0) / (1024 ** 3)
        tot_str = f"{tot_gb:.2f} GiB total" if tot_gb >= 1.0 else f"{(wd.get('wal_bytes') or 0) / (1024 ** 2):.0f} MiB total"
        ry = p1y + 66 + idx * 62
        parts.append(f'  <text x="{bx1}" y="{ry}" class="lg" style="font-size:12px">{e(label)} ({tot_str})</text>')
        bw = max(6.0, (bpt / max_bpt) * bmax1)
        parts.append(f'  <rect x="{bx1}" y="{ry + 9}" width="{bw:.1f}" height="20" rx="4.5" fill="{fill}"/>')
        parts.append(f'  <text x="{bx1 + bw + 8:.1f}" y="{ry + 23}" class="{cls}">{bpt:,.0f} B/tx</text>')

    # Right panel: Full Page Images (wal_fpi) & Checkpoint Buffers
    p2x, p2y, p2w, p2h = 488, 48, 438, 254
    parts.append(
        f'  <rect x="{p2x}" y="{p2y}" width="{p2w}" height="{p2h}" rx="14" fill="{p["panel"]}" stroke="{p["panel_stroke"]}" stroke-width="1"/>'
    )
    parts.append(f'  <text x="{p2x + 22}" y="{p2y + 30}" class="ptitle">Full Page Images (wal_fpi) Written</text>')

    fpi_vals = [wd.get("wal_fpi") or 0 for _, wd, _, _, _ in rows]
    max_fpi = max(fpi_vals + [1]) * 1.40
    bx2, bmax2 = p2x + 24, p2w - 158
    for idx, (label, wd, bd, fill, cls) in enumerate(rows):
        fpi = wd.get("wal_fpi") or 0
        ck_req = bd.get("checkpoints_req") or 0
        ck_buf = bd.get("buffers_checkpoint") or 0
        buf_str = f"{ck_buf/1e6:.2f}M" if ck_buf >= 1_000_000 else (f"{ck_buf/1e3:.0f}k" if ck_buf >= 1000 else f"{ck_buf}")
        ry = p2y + 66 + idx * 62
        parts.append(
            f'  <text x="{bx2}" y="{ry}" class="lg" style="font-size:12px">{e(label)} ({ck_req} req ckpt, {buf_str} pages)</text>'
        )
        bw = max(6.0, (fpi / max_fpi) * bmax2)
        parts.append(f'  <rect x="{bx2}" y="{ry + 9}" width="{bw:.1f}" height="20" rx="4.5" fill="{fill}"/>')
        fpi_lbl = f"{fpi:,} FPI" if fpi < 10000 else f"{fpi/1e6:.2f}M FPI" if fpi >= 1_000_000 else f"{fpi/1e3:.0f}k FPI"
        parts.append(f'  <text x="{bx2 + bw + 8:.1f}" y="{ry + 23}" class="{cls}">{fpi_lbl}</text>')

    parts.append("</svg>\n")
    (out_dir / f"wal-amplification_{theme}.svg").write_text("\n".join(parts), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results-dir", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--themes", nargs="+", default=["light", "dark"], choices=["light", "dark"])
    args = parser.parse_args()

    res, out = Path(args.results_dir), Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    oltp = json.loads((res / "oltp_summary.json").read_text(encoding="utf-8"))
    van_olap_p = res / "olap_vanilla_pg16.json"
    olap_van = json.loads(van_olap_p.read_text(encoding="utf-8")) if van_olap_p.exists() else None
    olap_csql = json.loads((res / "olap_cloudsql_pg16.json").read_text(encoding="utf-8"))
    olap_arow = json.loads((res / "olap_alloydb_row.json").read_text(encoding="utf-8"))
    olap_acol = json.loads((res / "olap_alloydb_columnar.json").read_text(encoding="utf-8"))

    van_htap_p = res / "htap_vanilla_pg16.json"
    htap_van = json.loads(van_htap_p.read_text(encoding="utf-8")) if van_htap_p.exists() else None
    htap_csql = json.loads((res / "htap_cloudsql_pg16.json").read_text(encoding="utf-8"))
    htap_alloy = json.loads((res / "htap_alloydb_columnar.json").read_text(encoding="utf-8"))

    for theme in args.themes:
        plot_oltp_scaling(oltp, out, theme)
        plot_write_stability(oltp, out, theme)
        plot_wal_amplification(oltp, out, theme)
        plot_olap_comparison(olap_van, olap_csql, olap_arow, olap_acol, out, theme)
        plot_htap_impact(htap_van, htap_csql, htap_alloy, out, theme)

    print(f"Generated {5 * len(args.themes)} minimal benchmark SVGs in {out}")


if __name__ == "__main__":
    main()

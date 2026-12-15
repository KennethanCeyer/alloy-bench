#!/usr/bin/env python3
"""
Generate cohesive monochrome 3-way benchmark SVG charts matching the exact visual grammar of
generate_diagrams.py and blog.sungmin.me: #F4F4F4 rounded canvas, crisp 1.4px #101216 panel frames
with centered top-border titles, pure white inner panels, and high-contrast stroked monochrome series.
Outputs paired Light and Dark SVGs from measured JSON results.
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
            "panel": "#0d0d0d",
            "frame": "#d4d4d8",
            "grid": "#27272a",
            "ink": "#ffffff",
            "bar_van_fill": "#141414",
            "bar_van_stroke": "#d4d4d8",
            "bar_csql_fill": "#52525b",
            "bar_csql_stroke": "#d4d4d8",
            "bar_arow_fill": "#a1a1aa",
            "bar_arow_stroke": "#ffffff",
            "bar_alloy_fill": "#ffffff",
            "bar_alloy_stroke": "#ffffff",
            "line_van": "#71717a",
            "line_csql": "#a1a1aa",
            "line_alloy": "#ffffff",
            "sub": "#a1a1aa",
            "muted": "#71717a",
            "area_opacity": "0.08",
        }
    return {
        "canvas": "#f4f4f4",
        "canvas_stroke": "none",
        "panel": "#f4f4f4",
        "frame": "#101216",
        "grid": "#d4d4d8",
        "ink": "#101216",
        "bar_van_fill": "#ffffff",
        "bar_van_stroke": "#101216",
        "bar_csql_fill": "#d4d4d8",
        "bar_csql_stroke": "#101216",
        "bar_arow_fill": "#71717a",
        "bar_arow_stroke": "#101216",
        "bar_alloy_fill": "#101216",
        "bar_alloy_stroke": "#101216",
        "line_van": "#71717a",
        "line_csql": "#52525b",
        "line_alloy": "#101216",
        "sub": "#52525b",
        "muted": "#71717a",
        "area_opacity": "0.05",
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
    <pattern id="hatch" width="6" height="6" patternTransform="rotate(45 0 0)" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="0" y2="6" stroke="{p['bar_van_stroke']}" stroke-width="1.2" stroke-opacity="0.32"/>
    </pattern>
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600&amp;family=Roboto+Mono:wght@400;500;600&amp;display=swap');
      .grp {{ font: 500 14px {FONT_SANS}; fill: {p['ink']}; }}
      .ptitle {{ font: 600 13px {FONT_SANS}; fill: {p['ink']}; }}
      .ax {{ font: 500 11.5px {FONT_MONO}; fill: {p['ink']}; }}
      .tk {{ font: 400 10.5px {FONT_MONO}; fill: {p['sub']}; }}
      .v {{ font: 600 10px {FONT_MONO}; fill: {p['ink']}; }}
      .vm {{ font: 500 10px {FONT_MONO}; fill: {p['sub']}; }}
      .lg {{ font: 500 12.5px {FONT_SANS}; fill: {p['ink']}; }}
      .nt {{ font: 400 11.5px {FONT_SANS}; fill: {p['sub']}; }}
    </style>
  </defs>
{bg}"""


def chart_frame(x: int, y: int, w: int, h: int, title: str, title_w: int, p: dict) -> list[str]:
    cx = x + w / 2
    tx = cx - title_w / 2
    return [
        f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{p["panel"]}" stroke="{p["frame"]}" stroke-width="1.4"/>',
        f'  <rect x="{tx:.1f}" y="{y - 11}" width="{title_w}" height="22" rx="4" fill="{p["canvas"]}"/>',
        f'  <text x="{cx:.1f}" y="{y + 4.5}" text-anchor="middle" class="grp">{e(title)}</text>',
    ]


def legend_swatch(x: int, y: int, fill: str, stroke: str, hatched: bool = False) -> list[str]:
    out = [f'  <rect x="{x}" y="{y}" width="12" height="12" rx="3" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>']
    if hatched:
        out.append(f'  <rect x="{x}" y="{y}" width="12" height="12" rx="3" fill="url(#hatch)"/>')
    return out


def styled_bar(x: float, y: float, w: float, h: float, fill: str, stroke: str, rx: float = 3.5, hatched: bool = False) -> list[str]:
    out = [f'  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>']
    if hatched:
        out.append(f'  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="url(#hatch)"/>')
    return out


def plot_oltp_scaling(oltp: dict, out_dir: Path, theme: str):
    p = palette(theme)
    clients = ["16", "32", "64", "128"]
    van = oltp.get("vanilla_pg16", {})
    csql = oltp.get("cloudsql_pg16", {})
    alloy = oltp.get("alloydb_pg16", {})

    series_defs = [
        ("Vanilla PG 16 (Sync HA)", van, p["bar_van_fill"], p["bar_van_stroke"], True, False),
        ("Cloud SQL PG 16 (HA)", csql, p["bar_csql_fill"], p["bar_csql_stroke"], False, False),
        ("AlloyDB PG 16", alloy, p["bar_alloy_fill"], p["bar_alloy_stroke"], False, True),
    ]

    w, h = 960, 386
    parts = [svg_head(w, h, "OLTP Concurrency Scaling (Fair Multi-Zone Sync HA)", p)]

    lx = 40
    for name, _, fill, stroke, hatched, _ in series_defs:
        parts.extend(legend_swatch(lx, 20, fill, stroke, hatched))
        parts.append(f'  <text x="{lx + 19}" y="31" class="lg">{e(name)}</text>')
        lx += 218 if len(name) > 18 else 196

    def panel(px, py, pw, ph, title, title_w, mode_key):
        parts.extend(chart_frame(px, py, pw, ph, title, title_w, p))

        cx, cy, cw, ch = px + 56, py + 44, pw - 74, ph - 92
        all_vals = [
            src.get(mode_key, {}).get(c, {}).get("tps") or 0
            for _, src, _, _, _, _ in series_defs
            for c in clients
        ]
        max_v = max(max(all_vals, default=1), 1) * 1.24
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

        bw, gap = 17, 6
        tot_w = 3 * bw + 2 * gap
        gw = cw / len(clients)

        for idx, c in enumerate(clients):
            gx = cx + gw * idx + gw / 2
            x0 = gx - tot_w / 2
            for si, (_, src, fill, stroke, hatched, is_primary) in enumerate(series_defs):
                val = src.get(mode_key, {}).get(c, {}).get("tps") or 0
                bh = max(2.0, (val / ymax) * ch)
                bx = x0 + si * (bw + gap)
                parts.extend(styled_bar(bx, cy + ch - bh, bw, bh, fill, stroke, 3.5, hatched))
                if is_primary:
                    lv = f"{val/1000:.1f}k" if val >= 10000 else f"{val:,.0f}"
                    parts.append(
                        f'  <text x="{bx + bw/2:.1f}" y="{cy + ch - bh - 7:.1f}" text-anchor="middle" class="v">{lv}</text>'
                    )
            parts.append(f'  <text x="{gx:.1f}" y="{cy + ch + 21:.1f}" text-anchor="middle" class="ax">{c}</text>')

        parts.append(f'  <text x="{cx + cw/2:.1f}" y="{py + ph - 12}" text-anchor="middle" class="nt">Concurrent Clients</text>')

    panel(36, 56, 434, 298, "Read-Write (TPS)", 152, "rw")
    panel(490, 56, 434, 298, "Read-Only (TPS)", 148, "ro")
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

    w, h = 960, 340
    parts = [svg_head(w, h, "150s Sustained Write Stability", p)]

    lx = 40
    parts.append(f'  <line x1="{lx}" y1="26" x2="{lx + 24}" y2="26" stroke="{p["line_alloy"]}" stroke-width="2.4" stroke-linecap="round"/>')
    parts.append(f'  <text x="{lx + 32}" y="31" class="lg">AlloyDB ({ca.get("tps", 0):,.0f} TPS)</text>')
    lx += 238

    parts.append(f'  <line x1="{lx}" y1="26" x2="{lx + 24}" y2="26" stroke="{p["line_csql"]}" stroke-width="1.9" stroke-dasharray="6 3" stroke-linecap="round"/>')
    parts.append(f'  <text x="{lx + 32}" y="31" class="lg" style="fill:{p["sub"]}">Cloud SQL HA ({cc.get("tps", 0):,.0f} TPS)</text>')
    lx += 264

    if sv:
        parts.append(f'  <line x1="{lx}" y1="26" x2="{lx + 24}" y2="26" stroke="{p["line_van"]}" stroke-width="1.6" stroke-dasharray="2 3" stroke-linecap="round"/>')
        parts.append(f'  <text x="{lx + 32}" y="31" class="lg" style="fill:{p["sub"]}">Vanilla Sync HA ({cv.get("tps", 0):,.0f} TPS)</text>')

    parts.extend(chart_frame(36, 56, 888, 254, "150-Second Sustained Write Throughput (64 Writers, 1s Samples)", 460, p))

    cx, cy, cw, ch = 102, 86, 796, 174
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
        parts.append(f'  <text x="{xx:.1f}" y="{cy + ch + 21:.1f}" text-anchor="middle" class="tk">{sec_tick}s</text>')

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
        parts.append(pl(sv, p["line_van"], 1.6, "2 3"))
    parts.append(pl(sc, p["line_csql"], 1.9, "6 3"))
    parts.append(pl(sa, p["line_alloy"], 2.4))
    parts.append("</svg>\n")
    (out_dir / f"write-stability_{theme}.svg").write_text("\n".join(parts), encoding="utf-8")


def plot_wal_amplification(oltp: dict, out_dir: Path, theme: str):
    p = palette(theme)
    engines = [
        ("Vanilla PG 16", "vanilla_pg16", p["bar_van_fill"], p["bar_van_stroke"], True, "vm"),
        ("Cloud SQL PG 16", "cloudsql_pg16", p["bar_csql_fill"], p["bar_csql_stroke"], False, "vm"),
        ("AlloyDB PG 16", "alloydb_pg16", p["bar_alloy_fill"], p["bar_alloy_stroke"], False, "v"),
    ]
    rows = []
    for label, key, fill, stroke, hatched, cls in engines:
        tel = oltp.get(key, {}).get("write_stress_telemetry", {})
        wd = tel.get("wal_delta", {})
        bd = tel.get("bgwriter_delta", {})
        if not wd:
            continue
        rows.append((label, wd, bd, fill, stroke, hatched, cls))
    if len(rows) < 2:
        return

    w, h = 960, 344
    parts = [svg_head(w, h, "WAL Amplification and Checkpoint Telemetry", p)]

    lx = 40
    for label, _, _, fill, stroke, hatched, _ in rows:
        parts.extend(legend_swatch(lx, 20, fill, stroke, hatched))
        parts.append(f'  <text x="{lx + 19}" y="31" class="lg">{e(label)}</text>')
        lx += 168

    # Left panel: WAL Bytes per Transaction
    p1x, p1y, p1w, p1h = 36, 56, 434, 256
    parts.extend(chart_frame(p1x, p1y, p1w, p1h, "WAL Volume per Transaction (Bytes)", 268, p))

    bpt_vals = [wd.get("wal_bytes_per_tx") or 0 for _, wd, _, _, _, _, _ in rows]
    max_bpt = max(bpt_vals + [1]) * 1.40
    bx1, bmax1 = p1x + 24, p1w - 154
    for idx, (label, wd, _, fill, stroke, hatched, cls) in enumerate(rows):
        bpt = wd.get("wal_bytes_per_tx") or 0
        tot_gb = (wd.get("wal_bytes") or 0) / (1024 ** 3)
        tot_str = f"{tot_gb:.2f} GiB total" if tot_gb >= 1.0 else f"{(wd.get('wal_bytes') or 0) / (1024 ** 2):.0f} MiB total"
        ry = p1y + 52 + idx * 66
        parts.append(f'  <text x="{bx1}" y="{ry}" class="lg" style="font-size:12px">{e(label)} ({tot_str})</text>')
        bw = max(6.0, (bpt / max_bpt) * bmax1)
        parts.extend(styled_bar(bx1, ry + 9, bw, 20, fill, stroke, 4.0, hatched))
        parts.append(f'  <text x="{bx1 + bw + 9:.1f}" y="{ry + 23}" class="{cls}">{bpt:,.0f} B/tx</text>')

    # Right panel: Full Page Images (wal_fpi) & Checkpoint Buffers
    p2x, p2y, p2w, p2h = 490, 56, 434, 256
    parts.extend(chart_frame(p2x, p2y, p2w, p2h, "Full Page Images (wal_fpi) & Checkpoints", 306, p))

    fpi_vals = [wd.get("wal_fpi") or 0 for _, wd, _, _, _, _, _ in rows]
    max_fpi = max(fpi_vals + [1]) * 1.42
    bx2, bmax2 = p2x + 24, p2w - 156
    for idx, (label, wd, bd, fill, stroke, hatched, cls) in enumerate(rows):
        fpi = wd.get("wal_fpi") or 0
        ck_req = bd.get("checkpoints_req") or 0
        ck_buf = bd.get("buffers_checkpoint") or 0
        buf_str = f"{ck_buf/1e6:.2f}M" if ck_buf >= 1_000_000 else (f"{ck_buf/1e3:.0f}k" if ck_buf >= 1000 else f"{ck_buf}")
        ry = p2y + 52 + idx * 66
        parts.append(
            f'  <text x="{bx2}" y="{ry}" class="lg" style="font-size:12px">{e(label)} ({ck_req} req ckpt, {buf_str} pages)</text>'
        )
        bw = max(6.0, (fpi / max_fpi) * bmax2)
        parts.extend(styled_bar(bx2, ry + 9, bw, 20, fill, stroke, 4.0, hatched))
        fpi_lbl = f"{fpi:,} FPI" if fpi < 10000 else f"{fpi/1e6:.2f}M FPI" if fpi >= 1_000_000 else f"{fpi/1e3:.0f}k FPI"
        parts.append(f'  <text x="{bx2 + bw + 9:.1f}" y="{ry + 23}" class="{cls}">{fpi_lbl}</text>')

    parts.append("</svg>\n")
    (out_dir / f"wal-amplification_{theme}.svg").write_text("\n".join(parts), encoding="utf-8")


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

    series = [
        ("Vanilla PG 16 (Sync HA)", olap_van, p["bar_van_fill"], p["bar_van_stroke"], True, False),
        ("Cloud SQL PG 16 (HA)", olap_csql, p["bar_csql_fill"], p["bar_csql_stroke"], False, False),
        ("AlloyDB (Row)", olap_arow, p["bar_arow_fill"], p["bar_arow_stroke"], False, False),
        ("AlloyDB (Columnar)", olap_acol, p["bar_alloy_fill"], p["bar_alloy_stroke"], False, True),
    ]

    row_h = 76
    w, h = 960, 102 + row_h * len(q_order)
    parts = [svg_head(w, h, "OLAP Query Latency Comparison", p)]

    lx = 40
    for name, _, fill, stroke, hatched, _ in series:
        parts.extend(legend_swatch(lx, 20, fill, stroke, hatched))
        parts.append(f'  <text x="{lx + 19}" y="31" class="lg">{e(name)}</text>')
        lx += 216 if len(name) > 20 else (196 if len(name) > 16 else 164)

    parts.extend(chart_frame(36, 56, 888, h - 82, "12.25M-Row OLAP Median Latency (Lower Is Faster)", 384, p))

    all_ms = [
        src.get("queries", {}).get(q, {}).get("exec_ms_median", 0)
        for q in q_order
        for _, src, _, _, _, _ in series
        if src
    ]
    max_ms = max(all_ms) * 1.16 if all_ms else 1000

    lx_lbl, bx, bmax = 58, 212, 520
    sy = 78

    for idx, q in enumerate(q_order):
        ry = sy + idx * row_h
        if idx > 0:
            parts.append(f'  <line x1="58" y1="{ry - 7}" x2="902" y2="{ry - 7}" stroke="{p["grid"]}" stroke-width="1"/>')
        parts.append(f'  <text x="{lx_lbl}" y="{ry + row_h / 2 - 2:.1f}" class="ptitle">{e(labels[q])}</text>')

        bh, bgap = 11.5, 3.8
        for bi, (_, src, fill, stroke, hatched, is_col) in enumerate(series):
            val = src.get("queries", {}).get(q, {}).get("exec_ms_median", 0) if src else 0
            by = ry + 3 + bi * (bh + bgap)
            bw = max(5.0, (val / max_ms) * bmax)
            parts.extend(styled_bar(bx, by, bw, bh, fill, stroke, 3.0, hatched))
            fv = f"{val:.3f} ms" if val < 10 else f"{val:,.0f} ms"
            cls = "v" if is_col else "vm"
            parts.append(f'  <text x="{bx + bw + 9:.1f}" y="{by + bh - 1.5:.1f}" class="{cls}">{fv}</text>')

    parts.append("</svg>\n")
    (out_dir / f"olap-latency_{theme}.svg").write_text("\n".join(parts), encoding="utf-8")


def plot_htap_impact(htap_van: dict | None, htap_csql: dict, htap_alloy: dict, out_dir: Path, theme: str):
    if not htap_csql or not htap_alloy:
        return
    p = palette(theme)

    engines = [
        ("Vanilla Sync HA", htap_van, p["bar_van_fill"], p["bar_van_stroke"], True, "vm"),
        ("Cloud SQL HA", htap_csql, p["bar_csql_fill"], p["bar_csql_stroke"], False, "vm"),
        ("AlloyDB", htap_alloy, p["bar_alloy_fill"], p["bar_alloy_stroke"], False, "v"),
    ]

    w, h = 960, 344
    parts = [svg_head(w, h, "Concurrent HTAP Interference", p)]

    parts.extend(legend_swatch(40, 20, p["bar_van_fill"], p["bar_van_stroke"], True))
    parts.append('  <text x="59" y="31" class="lg">OLTP Only (Baseline)</text>')
    parts.extend(legend_swatch(222, 20, p["bar_alloy_fill"], p["bar_alloy_stroke"], False))
    parts.append('  <text x="241" y="31" class="lg">OLTP + Concurrent Q2 OLAP</text>')

    # Left panel: OLTP TPS
    p1x, p1y, p1w, p1h = 36, 56, 434, 256
    parts.extend(chart_frame(p1x, p1y, p1w, p1h, "OLTP TPS Under Mixed Load (32 Clients)", 296, p))

    vals = [
        v
        for _, d, _, _, _, _ in engines
        if d
        for v in (d.get("oltp_only", {}).get("tps") or 0, d.get("oltp_concurrent", {}).get("tps") or 0)
    ]
    max_tps = max(vals + [1]) * 1.30
    cx, cy, cw, ch = p1x + 30, p1y + 44, p1w - 60, p1h - 108
    for i in range(4):
        yy = cy + ch - (i / 3) * ch
        parts.append(f'  <line x1="{cx}" y1="{yy:.1f}" x2="{cx + cw}" y2="{yy:.1f}" stroke="{p["grid"]}" stroke-width="1"/>')

    bw, gap = 28, 8
    for idx, (name, d, _, _, _, _) in enumerate(engines):
        if not d:
            continue
        v1 = d.get("oltp_only", {}).get("tps") or 0
        v2 = d.get("oltp_concurrent", {}).get("tps") or 0
        dr = d.get("oltp_tps_drop_pct") or 0
        gx = cx + (idx + 0.5) * (cw / len(engines))
        h1, h2 = (v1 / max_tps) * ch, (v2 / max_tps) * ch
        x1, x2 = gx - bw - gap / 2, gx + gap / 2
        parts.extend(styled_bar(x1, cy + ch - h1, bw, h1, p["bar_van_fill"], p["bar_van_stroke"], 4.0, True))
        parts.append(f'  <text x="{x1 + bw/2:.1f}" y="{cy + ch - h1 - 6:.1f}" text-anchor="middle" class="vm">{v1:,.0f}</text>')
        parts.extend(styled_bar(x2, cy + ch - h2, bw, h2, p["bar_alloy_fill"], p["bar_alloy_stroke"], 4.0, False))
        parts.append(f'  <text x="{x2 + bw/2:.1f}" y="{cy + ch - h2 - 6:.1f}" text-anchor="middle" class="v">{v2:,.0f}</text>')
        parts.append(f'  <text x="{gx:.1f}" y="{cy + ch + 21:.1f}" text-anchor="middle" class="lg" style="font-size:11.5px">{e(name)}</text>')
        parts.append(f'  <text x="{gx:.1f}" y="{cy + ch + 37:.1f}" text-anchor="middle" class="tk">-{abs(dr):.1f}%</text>')

    # Right panel: Concurrent OLAP latency
    p2x, p2y, p2w, p2h = 490, 56, 434, 256
    parts.extend(chart_frame(p2x, p2y, p2w, p2h, "Concurrent Q2 OLAP Median (ms)", 246, p))

    lats = [d.get("olap_median_ms") or 0 for _, d, _, _, _, _ in engines if d]
    max_lat = max(lats + [1]) * 1.36
    bx, bmax = p2x + 24, p2w - 148
    for ridx, (name, d, fill, stroke, hatched, cls) in enumerate(engines):
        if not d:
            continue
        lat = d.get("olap_median_ms") or 0
        cnt = d.get("olap_queries_completed") or 0
        ry = p2y + 52 + ridx * 66
        parts.append(f'  <text x="{bx}" y="{ry}" class="lg" style="font-size:12px">{e(name)} ({cnt} runs)</text>')
        bar_w = max(8.0, (lat / max_lat) * bmax)
        parts.extend(styled_bar(bx, ry + 9, bar_w, 20, fill, stroke, 4.0, hatched))
        parts.append(f'  <text x="{bx + bar_w + 9:.1f}" y="{ry + 23}" class="{cls}">{lat:,.0f} ms</text>')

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

    print(f"Generated {5 * len(args.themes)} unified benchmark SVGs in {out}")


if __name__ == "__main__":
    main()

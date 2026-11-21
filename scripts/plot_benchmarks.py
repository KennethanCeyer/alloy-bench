#!/usr/bin/env python3
"""
Generate blog.sungmin.me-styled benchmark charts (monotone, borderless, crisp typography)
from real GCP benchmark JSON outputs.
Produces both Korean (-ko.svg) and English (-en.svg) charts.
"""

import argparse
import html
import json
from pathlib import Path

def e(s: str) -> str:
    return html.escape(str(s), quote=False)

FONT_SANS = "'Plus Jakarta Sans', 'Pretendard', -apple-system, BlinkMacSystemFont, 'Apple SD Gothic Neo', sans-serif"
FONT_MONO = "'Roboto Mono', ui-monospace, SFMono-Regular, Menlo, monospace"

# Monotone palette aligned with blog.sungmin.me (#101216 ink, soft neutral grays, 1 subtle slate accent)
C_INK = "#101216"
C_DARK = "#2c323b"
C_MID = "#7b8494"
C_LIGHT = "#c9ced6"
C_SURFACE = "#f6f7f9"
C_GRID = "#ebedf0"
C_SUB = "#525866"


def svg_header(width: int, height: int, aria: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{aria}">
  <defs>
    <style>
      .eyebrow {{ font: 600 11px {FONT_MONO}; fill: #6b7280; letter-spacing: 0.08em; }}
      .title {{ font: 700 22px {FONT_SANS}; fill: {C_INK}; letter-spacing: -0.02em; }}
      .subtitle {{ font: 400 13px {FONT_SANS}; fill: {C_SUB}; }}
      .panel-title {{ font: 600 14.5px {FONT_SANS}; fill: {C_INK}; }}
      .axis-label {{ font: 500 11.5px {FONT_MONO}; fill: {C_SUB}; }}
      .tick {{ font: 400 11px {FONT_MONO}; fill: #6b7280; }}
      .val {{ font: 600 11px {FONT_MONO}; fill: {C_INK}; }}
      .val-muted {{ font: 500 11px {FONT_MONO}; fill: {C_SUB}; }}
      .legend {{ font: 500 12px {FONT_SANS}; fill: {C_INK}; }}
      .note {{ font: 400 11.5px {FONT_SANS}; fill: #6b7280; }}
    </style>
  </defs>
  <rect width="{width}" height="{height}" fill="#ffffff"/>
"""


def plot_oltp_scaling(oltp: dict, out_dir: Path, lang: str):
    clients = ["16", "32", "64", "128"]
    alloy = oltp.get("alloydb_pg16", {})
    csql = oltp.get("cloudsql_pg16", {})

    rw_alloy = [alloy.get("rw", {}).get(c, {}).get("tps") or 0 for c in clients]
    rw_csql = [csql.get("rw", {}).get(c, {}).get("tps") or 0 for c in clients]
    ro_alloy = [alloy.get("ro", {}).get(c, {}).get("tps") or 0 for c in clients]
    ro_csql = [csql.get("ro", {}).get(c, {}).get("tps") or 0 for c in clients]

    if lang == "ko":
        eyebrow = "OLTP BENCHMARK · PGBENCH SCALE 200 · 4 VCPU · POSTGRESQL 16"
        title = "동시 클라이언트 수에 따른 OLTP 처리량 비교"
        subtitle = "동일 리전(us-central1) 내 n2-standard-8 클라이언트에서 30초간 측정한 초당 트랜잭션 수(TPS)"
        p1_title = "Read-Write (TPC-B 유사)"
        p2_title = "Read-Only (Select-Only)"
        x_label = "동시 클라이언트 수"
        leg_alloy = "AlloyDB for PostgreSQL 16"
        leg_csql = "Cloud SQL for PostgreSQL 16 (PD-SSD)"
    else:
        eyebrow = "OLTP BENCHMARK · PGBENCH SCALE 200 · 4 VCPU · POSTGRESQL 16"
        title = "OLTP Throughput Scaling Across Concurrency Levels"
        subtitle = "Transactions per second (TPS) over 30s runs from an n2-standard-8 client in us-central1"
        p1_title = "Read-Write (TPC-B-like)"
        p2_title = "Read-Only (Select-Only)"
        x_label = "Concurrent clients"
        leg_alloy = "AlloyDB for PostgreSQL 16"
        leg_csql = "Cloud SQL for PostgreSQL 16 (PD-SSD)"

    w, h = 1120, 480
    parts = [svg_header(w, h, title)]
    parts.append(f'  <text x="48" y="44" class="eyebrow">{eyebrow}</text>')
    parts.append(f'  <text x="48" y="74" class="title">{title}</text>')
    parts.append(f'  <text x="48" y="98" class="subtitle">{subtitle}</text>')

    # Legend (top right)
    parts.append(f'  <rect x="590" y="54" width="12" height="12" rx="3" fill="{C_INK}"/>')
    parts.append(f'  <text x="608" y="64" class="legend">{leg_alloy}</text>')
    parts.append(f'  <rect x="806" y="54" width="12" height="12" rx="3" fill="{C_LIGHT}"/>')
    parts.append(f'  <text x="824" y="64" class="legend">{leg_csql}</text>')

    def draw_panel(px, py, pw, ph, ptitle, vals_a, vals_c):
        parts.append(f'  <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14" fill="{C_SURFACE}"/>')
        parts.append(f'  <text x="{px + 24}" y="{py + 32}" class="panel-title">{ptitle}</text>')

        chart_x = px + 68
        chart_y = py + 56
        chart_w = pw - 96
        chart_h = ph - 110

        max_v = max(max(vals_a), max(vals_c), 1) * 1.18
        # Nice round ceiling
        step = max(1, int(max_v / 4))
        # Round step to 1-2 sig digits
        mag = 10 ** (len(str(step)) - 1)
        step = ((step + mag - 1) // mag) * mag
        y_max = step * 4

        for i in range(5):
            yv = step * i
            yy = chart_y + chart_h - (yv / y_max) * chart_h
            parts.append(f'  <line x1="{chart_x}" y1="{yy:.1f}" x2="{chart_x + chart_w}" y2="{yy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
            lbl = f"{yv/1000:.0f}k" if yv >= 10000 else f"{yv:,}"
            parts.append(f'  <text x="{chart_x - 10}" y="{yy + 4:.1f}" text-anchor="end" class="tick">{lbl}</text>')

        group_w = chart_w / len(clients)
        bar_w = 26
        gap = 12
        for idx, c in enumerate(clients):
            gx = chart_x + group_w * idx + group_w / 2
            va, vc = vals_a[idx], vals_c[idx]
            ha = (va / y_max) * chart_h
            hc = (vc / y_max) * chart_h

            # AlloyDB bar
            xa = gx - bar_w - gap / 2
            ya = chart_y + chart_h - ha
            parts.append(f'  <rect x="{xa:.1f}" y="{ya:.1f}" width="{bar_w}" height="{ha:.1f}" rx="5" fill="{C_INK}"/>')
            lbl_a = f"{va/1000:.1f}k" if va >= 10000 else f"{va:,.0f}"
            parts.append(f'  <text x="{xa + bar_w/2:.1f}" y="{ya - 7:.1f}" text-anchor="middle" class="val">{lbl_a}</text>')

            # Cloud SQL bar
            xc = gx + gap / 2
            yc = chart_y + chart_h - hc
            parts.append(f'  <rect x="{xc:.1f}" y="{yc:.1f}" width="{bar_w}" height="{hc:.1f}" rx="5" fill="{C_LIGHT}"/>')
            lbl_c = f"{vc/1000:.1f}k" if vc >= 10000 else f"{vc:,.0f}"
            parts.append(f'  <text x="{xc + bar_w/2:.1f}" y="{yc - 7:.1f}" text-anchor="middle" class="val-muted">{lbl_c}</text>')

            parts.append(f'  <text x="{gx:.1f}" y="{chart_y + chart_h + 22:.1f}" text-anchor="middle" class="axis-label">{c}</text>')

        parts.append(f'  <text x="{chart_x + chart_w/2:.1f}" y="{py + ph - 12}" text-anchor="middle" class="note">{x_label}</text>')

    draw_panel(48, 122, 498, 326, p1_title, rw_alloy, rw_csql)
    draw_panel(574, 122, 498, 326, p2_title, ro_alloy, ro_csql)

    parts.append("</svg>\n")
    (out_dir / f"oltp-scaling-{lang}.svg").write_text("\n".join(parts), encoding="utf-8")


def plot_write_stability(oltp: dict, out_dir: Path, lang: str):
    sa = oltp.get("alloydb_pg16", {}).get("write_stress", {}).get("series", [])
    sc = oltp.get("cloudsql_pg16", {}).get("write_stress", {}).get("series", [])
    ca = oltp.get("alloydb_pg16", {}).get("write_stress", {})
    cc = oltp.get("cloudsql_pg16", {}).get("write_stress", {})

    if not sa and not sc:
        return

    if lang == "ko":
        eyebrow = "WRITE STABILITY · 150S SUSTAINED WAL STRESS · 64 CLIENTS · 1S INTERVAL"
        title = "지속 쓰기 부하에서의 초당 TPS 안정성 추이"
        subtitle = f"AlloyDB (평균 {ca.get('tps', 0):,.0f} TPS · CV {ca.get('series_tps_cv', 0):.3f}) vs Cloud SQL (평균 {cc.get('tps', 0):,.0f} TPS · CV {cc.get('series_tps_cv', 0):.3f})"
        x_label = "경과 시간 (초)"
        leg_a = "AlloyDB for PostgreSQL 16 (WAL 델타 전송)"
        leg_c = "Cloud SQL for PostgreSQL 16 (PD-SSD 체크포인트 포함)"
    else:
        eyebrow = "WRITE STABILITY · 150S SUSTAINED WAL STRESS · 64 CLIENTS · 1S INTERVAL"
        title = "Throughput Stability Under 150-Second Sustained Write Load"
        subtitle = f"AlloyDB (mean {ca.get('tps', 0):,.0f} TPS · CV {ca.get('series_tps_cv', 0):.3f}) vs Cloud SQL (mean {cc.get('tps', 0):,.0f} TPS · CV {cc.get('series_tps_cv', 0):.3f})"
        x_label = "Elapsed time (seconds)"
        leg_a = "AlloyDB for PostgreSQL 16 (WAL delta stream)"
        leg_c = "Cloud SQL for PostgreSQL 16 (PD-SSD + checkpoints)"

    w, h = 1120, 420
    parts = [svg_header(w, h, title)]
    parts.append(f'  <text x="48" y="44" class="eyebrow">{eyebrow}</text>')
    parts.append(f'  <text x="48" y="74" class="title">{title}</text>')
    parts.append(f'  <text x="48" y="98" class="subtitle">{subtitle}</text>')

    parts.append(f'  <rect x="48" y="118" width="1024" height="270" rx="14" fill="{C_SURFACE}"/>')

    # Legend inside top of panel
    parts.append(f'  <line x1="76" y1="142" x2="100" y2="142" stroke="{C_INK}" stroke-width="2.5"/>')
    parts.append(f'  <text x="108" y="146" class="legend">{leg_a}</text>')
    parts.append(f'  <line x1="450" y1="142" x2="474" y2="142" stroke="{C_MID}" stroke-width="2" stroke-dasharray="5 3"/>')
    parts.append(f'  <text x="482" y="146" class="legend" style="fill:{C_SUB}">{leg_c}</text>')

    cx, cy, cw, ch = 116, 166, 924, 174
    all_tps = [p["tps"] for p in sa] + [p["tps"] for p in sc]
    max_tps = max(all_tps) * 1.15 if all_tps else 1000
    step = max(1, int(max_tps / 4))
    mag = 10 ** (len(str(step)) - 1)
    step = ((step + mag - 1) // mag) * mag
    y_max = step * 4
    max_sec = max([p["sec"] for p in sa + sc], default=150)

    for i in range(5):
        yv = step * i
        yy = cy + ch - (yv / y_max) * ch
        parts.append(f'  <line x1="{cx}" y1="{yy:.1f}" x2="{cx + cw}" y2="{yy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')
        parts.append(f'  <text x="{cx - 10}" y="{yy + 4:.1f}" text-anchor="end" class="tick">{yv:,}</text>')

    for sec_tick in range(0, int(max_sec) + 1, 30):
        xx = cx + (sec_tick / max_sec) * cw
        parts.append(f'  <text x="{xx:.1f}" y="{cy + ch + 20:.1f}" text-anchor="middle" class="tick">{sec_tick}s</text>')

    def polyline(series, stroke, width, dash=""):
        if not series:
            return ""
        pts = " ".join(
            f"{cx + (p['sec'] / max_sec) * cw:.1f},{cy + ch - (p['tps'] / y_max) * ch:.1f}"
            for p in series
        )
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        return f'  <polyline fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round"{dash_attr} points="{pts}"/>'

    # Subtle area under AlloyDB
    if sa:
        area_pts = (
            f"{cx:.1f},{cy + ch:.1f} "
            + " ".join(f"{cx + (p['sec'] / max_sec) * cw:.1f},{cy + ch - (p['tps'] / y_max) * ch:.1f}" for p in sa)
            + f" {cx + (sa[-1]['sec'] / max_sec) * cw:.1f},{cy + ch:.1f}"
        )
        parts.append(f'  <polygon fill="{C_INK}" fill-opacity="0.06" points="{area_pts}"/>')

    parts.append(polyline(sc, C_MID, 1.8, "5 3"))
    parts.append(polyline(sa, C_INK, 2.2))
    parts.append(f'  <text x="{cx + cw/2:.1f}" y="378" text-anchor="middle" class="note">{x_label}</text>')
    parts.append("</svg>\n")
    (out_dir / f"write-stability-{lang}.svg").write_text("\n".join(parts), encoding="utf-8")


def plot_olap_comparison(olap_csql: dict, olap_arow: dict, olap_acol: dict, out_dir: Path, lang: str):
    q_order = ["Q1_full_scan_agg", "Q2_date_range_agg", "Q3_star_join_3way", "Q4_wide_narrow_proj", "Q5_point_lookup"]
    labels = {
        "ko": {
            "Q1_full_scan_agg": ("Q1 · 전체 스캔 집계", "10M 행 · 다중 집계"),
            "Q2_date_range_agg": ("Q2 · 6개월 범위 집계", "조건절 필터 + 그룹화"),
            "Q3_star_join_3way": ("Q3 · 3-Way 스타 조인", "10M × 2M × 200K"),
            "Q4_wide_narrow_proj": ("Q4 · 와이드 테이블 3컬럼", "16컬럼 중 3개만 조회"),
            "Q5_point_lookup": ("Q5 · B-Tree 포인트 조회", "단일 주문 ID 대조군"),
        },
        "en": {
            "Q1_full_scan_agg": ("Q1 · Full-Scan Aggregation", "10M rows · multi-metric"),
            "Q2_date_range_agg": ("Q2 · 6-Month Range Roll-up", "Predicate filter + group"),
            "Q3_star_join_3way": ("Q3 · 3-Way Star Join", "10M × 2M × 200K"),
            "Q4_wide_narrow_proj": ("Q4 · Narrow Projection", "3 of 16 wide columns"),
            "Q5_point_lookup": ("Q5 · B-Tree Point Lookup", "Single order_id control"),
        },
    }[lang]

    if lang == "ko":
        eyebrow = "OLAP &amp; HYBRID EXECUTION · MEDIAN EXECUTION TIME (MS, LOWER IS BETTER)"
        title = "분석 쿼리 실행 시간 비교: Cloud SQL vs AlloyDB Row vs Columnar"
        subtitle = "10M 행 팩트 테이블 대상 5회 반복 측정 중앙값(ms). Q5는 인덱스를 쓰는 OLTP 대조 쿼리다."
        leg1 = "Cloud SQL PG 16 (Row)"
        leg2 = "AlloyDB PG 16 (Columnar OFF)"
        leg3 = "AlloyDB PG 16 (Columnar ON)"
    else:
        eyebrow = "OLAP &amp; HYBRID EXECUTION · MEDIAN EXECUTION TIME (MS, LOWER IS BETTER)"
        title = "Analytical Query Latency: Cloud SQL vs AlloyDB Row vs Columnar"
        subtitle = "Median server execution time (ms) over 5 runs on 10M lineitems. Q5 is a B-tree index control query."
        leg1 = "Cloud SQL PG 16 (Row)"
        leg2 = "AlloyDB PG 16 (Columnar OFF)"
        leg3 = "AlloyDB PG 16 (Columnar ON)"

    # Horizontal grouped bar chart (cleaner for long latency ratios!)
    w, h = 1120, 560
    parts = [svg_header(w, h, title)]
    parts.append(f'  <text x="48" y="44" class="eyebrow">{eyebrow}</text>')
    parts.append(f'  <text x="48" y="74" class="title">{title}</text>')
    parts.append(f'  <text x="48" y="98" class="subtitle">{subtitle}</text>')

    # Legend
    parts.append(f'  <rect x="48" y="114" width="12" height="12" rx="3" fill="{C_LIGHT}"/>')
    parts.append(f'  <text x="66" y="124" class="legend">{leg1}</text>')
    parts.append(f'  <rect x="268" y="114" width="12" height="12" rx="3" fill="{C_MID}"/>')
    parts.append(f'  <text x="286" y="124" class="legend">{leg2}</text>')
    parts.append(f'  <rect x="520" y="114" width="12" height="12" rx="3" fill="{C_INK}"/>')
    parts.append(f'  <text x="538" y="124" class="legend">{leg3}</text>')

    parts.append(f'  <rect x="48" y="138" width="1024" height="394" rx="14" fill="{C_SURFACE}"/>')

    # Compute max across Q1-Q4 (exclude Q5 tiny ms from scaling, render cleanly with min bar width)
    all_ms = []
    for q in q_order:
        for d in (olap_csql, olap_arow, olap_acol):
            v = d.get("queries", {}).get(q, {}).get("exec_ms_median", 0)
            all_ms.append(v)
    max_ms = max(all_ms) * 1.18 if all_ms else 1000

    label_x = 72
    bar_x = 290
    bar_max_w = 540
    row_h = 72
    start_y = 160

    for idx, q in enumerate(q_order):
        ry = start_y + idx * row_h
        if idx > 0:
            parts.append(f'  <line x1="72" y1="{ry - 6}" x2="1048" y2="{ry - 6}" stroke="{C_GRID}" stroke-width="1"/>')

        t_main, t_sub = labels[q]
        parts.append(f'  <text x="{label_x}" y="{ry + 24}" class="panel-title" style="font-size:13.5px">{t_main}</text>')
        parts.append(f'  <text x="{label_x}" y="{ry + 43}" class="note">{t_sub}</text>')

        v_csql = olap_csql.get("queries", {}).get(q, {}).get("exec_ms_median", 0)
        v_arow = olap_arow.get("queries", {}).get(q, {}).get("exec_ms_median", 0)
        v_acol = olap_acol.get("queries", {}).get(q, {}).get("exec_ms_median", 0)

        bars = [
            (v_csql, C_LIGHT, C_SUB, False),
            (v_arow, C_MID, C_SUB, False),
            (v_acol, C_INK, C_INK, True),
        ]
        bh = 15
        bgap = 5
        for bi, (val, fill, txt_c, is_col) in enumerate(bars):
            by = ry + 6 + bi * (bh + bgap)
            bw = max(4.0, (val / max_ms) * bar_max_w)
            parts.append(f'  <rect x="{bar_x}" y="{by}" width="{bw:.1f}" height="{bh}" rx="4" fill="{fill}"/>')
            speedup = ""
            if is_col and val > 0 and v_csql > 0 and q != "Q5_point_lookup":
                ratio = v_csql / val
                speedup = f"  ({ratio:.1f}x vs Cloud SQL)"
            fmt_val = f"{val:.2f} ms" if val < 10 else f"{val:,.1f} ms"
            cls = "val" if is_col else "val-muted"
            parts.append(f'  <text x="{bar_x + bw + 10:.1f}" y="{by + 11.5:.1f}" class="{cls}">{fmt_val}{speedup}</text>')

    parts.append("</svg>\n")
    (out_dir / f"olap-latency-{lang}.svg").write_text("\n".join(parts), encoding="utf-8")


def plot_htap_impact(htap_csql: dict, htap_alloy: dict, out_dir: Path, lang: str):
    if not htap_csql or not htap_alloy:
        return

    if lang == "ko":
        eyebrow = "HTAP INTERFERENCE · 32 OLTP CLIENTS + CONCURRENT OLAP AGGREGATION (45S)"
        title = "OLTP 쓰기 부하와 분석 쿼리 동시 실행 시 간섭 비교"
        subtitle = "32개 OLTP 클라이언트가 동시에 쓰기를 수행하는 동안 10M 행 범위 집계 쿼리를 반복 실행한 결과"
        p1_title = "OLTP 처리량 유지 (TPS)"
        p2_title = "동시 분석 쿼리 중앙 지연 (ms, 낮을수록 유리)"
        lbl_only = "OLTP 단독"
        lbl_conc = "OLTP + OLAP 동시"
        lbl_csql = "Cloud SQL PG 16"
        lbl_alloy = "AlloyDB Columnar"
    else:
        eyebrow = "HTAP INTERFERENCE · 32 OLTP CLIENTS + CONCURRENT OLAP AGGREGATION (45S)"
        title = "HTAP Interference: Concurrent OLTP Writes and Analytical Scans"
        subtitle = "32 concurrent pgbench write clients alongside a continuous 10M-row analytical aggregation loop over 45s"
        p1_title = "OLTP Throughput Retention (TPS)"
        p2_title = "Concurrent OLAP Median Latency (ms, lower is better)"
        lbl_only = "OLTP only"
        lbl_conc = "OLTP + OLAP"
        lbl_csql = "Cloud SQL PG 16"
        lbl_alloy = "AlloyDB Columnar"

    w, h = 1120, 430
    parts = [svg_header(w, h, title)]
    parts.append(f'  <text x="48" y="44" class="eyebrow">{eyebrow}</text>')
    parts.append(f'  <text x="48" y="74" class="title">{title}</text>')
    parts.append(f'  <text x="48" y="98" class="subtitle">{subtitle}</text>')

    # Panel 1: OLTP TPS before vs during OLAP
    px, py, pw, ph = 48, 120, 520, 280
    parts.append(f'  <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14" fill="{C_SURFACE}"/>')
    parts.append(f'  <text x="{px + 24}" y="{py + 32}" class="panel-title">{p1_title}</text>')

    parts.append(f'  <rect x="{px + 24}" y="{py + 46}" width="11" height="11" rx="2.5" fill="{C_LIGHT}"/>')
    parts.append(f'  <text x="{px + 41}" y="{py + 56}" class="note">{lbl_only}</text>')
    parts.append(f'  <rect x="{px + 140}" y="{py + 46}" width="11" height="11" rx="2.5" fill="{C_INK}"/>')
    parts.append(f'  <text x="{px + 157}" y="{py + 56}" class="note">{lbl_conc}</text>')

    c_only = htap_csql.get("oltp_only", {}).get("tps") or 0
    c_conc = htap_csql.get("oltp_concurrent", {}).get("tps") or 0
    a_only = htap_alloy.get("oltp_only", {}).get("tps") or 0
    a_conc = htap_alloy.get("oltp_concurrent", {}).get("tps") or 0
    c_drop = htap_csql.get("oltp_tps_drop_pct") or 0
    a_drop = htap_alloy.get("oltp_tps_drop_pct") or 0

    max_tps = max(c_only, c_conc, a_only, a_conc, 1) * 1.25
    chart_x, chart_y, chart_w, chart_h = px + 64, py + 76, pw - 96, 152

    for i in range(4):
        yy = chart_y + chart_h - (i / 3) * chart_h
        parts.append(f'  <line x1="{chart_x}" y1="{yy:.1f}" x2="{chart_x + chart_w}" y2="{yy:.1f}" stroke="{C_GRID}" stroke-width="1"/>')

    groups = [
        (lbl_csql, c_only, c_conc, c_drop),
        (lbl_alloy, a_only, a_conc, a_drop),
    ]
    bw = 44
    gap = 12
    for idx, (gname, v1, v2, drop) in enumerate(groups):
        gx = chart_x + (idx + 0.5) * (chart_w / 2)
        h1 = (v1 / max_tps) * chart_h
        h2 = (v2 / max_tps) * chart_h
        x1 = gx - bw - gap / 2
        x2 = gx + gap / 2
        parts.append(f'  <rect x="{x1:.1f}" y="{chart_y + chart_h - h1:.1f}" width="{bw}" height="{h1:.1f}" rx="5" fill="{C_LIGHT}"/>')
        parts.append(f'  <text x="{x1 + bw/2:.1f}" y="{chart_y + chart_h - h1 - 7:.1f}" text-anchor="middle" class="val-muted">{v1:,.0f}</text>')
        parts.append(f'  <rect x="{x2:.1f}" y="{chart_y + chart_h - h2:.1f}" width="{bw}" height="{h2:.1f}" rx="5" fill="{C_INK}"/>')
        parts.append(f'  <text x="{x2 + bw/2:.1f}" y="{chart_y + chart_h - h2 - 7:.1f}" text-anchor="middle" class="val">{v2:,.0f}</text>')
        sign = "-" if drop >= 0 else "+"
        parts.append(f'  <text x="{gx:.1f}" y="{chart_y + chart_h + 22:.1f}" text-anchor="middle" class="legend">{gname}</text>')
        parts.append(f'  <text x="{gx:.1f}" y="{chart_y + chart_h + 40:.1f}" text-anchor="middle" class="tick">({sign}{abs(drop):.1f}%)</text>')

    # Panel 2: Concurrent OLAP latency
    p2x, p2y, p2w, p2h = 592, 120, 480, 280
    parts.append(f'  <rect x="{p2x}" y="{p2y}" width="{p2w}" height="{p2h}" rx="14" fill="{C_SURFACE}"/>')
    parts.append(f'  <text x="{p2x + 24}" y="{p2y + 32}" class="panel-title">{p2_title}</text>')

    c_olap = htap_csql.get("olap_median_ms") or 0
    a_olap = htap_alloy.get("olap_median_ms") or 0
    c_cnt = htap_csql.get("olap_queries_completed") or 0
    a_cnt = htap_alloy.get("olap_queries_completed") or 0
    max_lat = max(c_olap, a_olap, 1) * 1.25

    bx = p2x + 24
    bmax = p2w - 130
    rows = [
        (lbl_csql, c_olap, c_cnt, C_LIGHT, "val-muted"),
        (lbl_alloy, a_olap, a_cnt, C_INK, "val"),
    ]
    for ridx, (rname, lat, cnt, fill, cls) in enumerate(rows):
        ry = p2y + 84 + ridx * 90
        parts.append(f'  <text x="{bx}" y="{ry}" class="legend">{rname}</text>')
        q_suffix = f" ({cnt}회 완료)" if lang == "ko" else f" ({cnt} queries completed)"
        parts.append(f'  <text x="{bx + 150}" y="{ry}" class="note">{q_suffix}</text>')
        bar_w = max(8.0, (lat / max_lat) * bmax)
        parts.append(f'  <rect x="{bx}" y="{ry + 12}" width="{bar_w:.1f}" height="28" rx="6" fill="{fill}"/>')
        parts.append(f'  <text x="{bx + bar_w + 10:.1f}" y="{ry + 31}" class="{cls}">{lat:,.1f} ms</text>')

    if a_olap > 0 and c_olap > 0:
        speedup = c_olap / a_olap
        note_txt = f"동시 쓰기 부하 하에서 AlloyDB Columnar 분석 지연 {speedup:.1f}x 단축" if lang == "ko" else f"AlloyDB Columnar cuts concurrent analytical latency by {speedup:.1f}x"
        parts.append(f'  <text x="{bx}" y="{p2y + p2h - 20}" class="note">{note_txt}</text>')

    parts.append("</svg>\n")
    (out_dir / f"htap-impact-{lang}.svg").write_text("\n".join(parts), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results-dir", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    res = Path(args.results_dir)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    oltp = json.loads((res / "oltp_summary.json").read_text(encoding="utf-8"))
    olap_csql = json.loads((res / "olap_cloudsql_pg16.json").read_text(encoding="utf-8"))
    olap_arow = json.loads((res / "olap_alloydb_row.json").read_text(encoding="utf-8"))
    olap_acol = json.loads((res / "olap_alloydb_columnar.json").read_text(encoding="utf-8"))
    htap_csql = json.loads((res / "htap_cloudsql_pg16.json").read_text(encoding="utf-8")) if (res / "htap_cloudsql_pg16.json").exists() else {}
    htap_alloy = json.loads((res / "htap_alloydb_columnar.json").read_text(encoding="utf-8")) if (res / "htap_alloydb_columnar.json").exists() else {}

    for lang in ("ko", "en"):
        plot_oltp_scaling(oltp, out, lang)
        plot_write_stability(oltp, out, lang)
        plot_olap_comparison(olap_csql, olap_arow, olap_acol, out, lang)
        plot_htap_impact(htap_csql, htap_alloy, out, lang)

    print(f"Generated benchmark SVGs in {out}")


if __name__ == "__main__":
    main()

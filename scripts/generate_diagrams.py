#!/usr/bin/env python3
"""
Minimal, diagram-first architecture SVGs for blog.sungmin.me.
No slide headers, no paragraphs, no pill clutter. Clean monotone geometry and short labels only.
"""

from pathlib import Path
import argparse
import html

FONT_SANS = "'Plus Jakarta Sans', 'Pretendard', -apple-system, BlinkMacSystemFont, 'Apple SD Gothic Neo', sans-serif"
FONT_MONO = "'Roboto Mono', ui-monospace, SFMono-Regular, Menlo, monospace"

STYLE = f"""
  <defs>
    <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#101216"/>
    </marker>
    <marker id="arr-m" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#8b92a1"/>
    </marker>
    <style>
      .zone {{ font: 600 11px {FONT_MONO}; fill: #6b7280; letter-spacing: 0.08em; }}
      .lbl {{ font: 600 14px {FONT_SANS}; fill: #101216; }}
      .sub {{ font: 400 12px {FONT_SANS}; fill: #525866; }}
      .mono {{ font: 500 12px {FONT_MONO}; fill: #101216; }}
      .lbl-w {{ font: 600 14px {FONT_SANS}; fill: #ffffff; }}
      .sub-w {{ font: 400 12px {FONT_SANS}; fill: #d1d5db; }}
      .mono-w {{ font: 500 12px {FONT_MONO}; fill: #ffffff; }}
      .edge {{ font: 500 11.5px {FONT_MONO}; fill: #374151; }}
      .surf {{ fill: #f6f7f9; }}
      .surf2 {{ fill: #eceff3; }}
      .card {{ fill: #ffffff; }}
      .dark {{ fill: #101216; }}
      .ln {{ fill: none; stroke: #101216; stroke-width: 1.6; marker-end: url(#arr); }}
      .ln-m {{ fill: none; stroke: #8b92a1; stroke-width: 1.4; stroke-dasharray: 5 4; marker-end: url(#arr-m); }}
    </style>
  </defs>
"""


def esc(d: dict) -> dict:
    return {k: html.escape(v, quote=False) for k, v in d.items()}


def build_architecture_svg(lang: str) -> str:
    t = esc({
        "compute": "COMPUTE TIER",
        "primary": "Primary",
        "readpool": "Read Pool (<= 20)",
        "pg_exec": "PostgreSQL 16 + Buffer Pool",
        "nvme": "NVMe Ultra-Fast Cache",
        "col": "Columnar Engine (SIMD)",
        "r_pg": "Shared Volume Read",
        "r_inv": "WAL Buffer Invalidation",
        "r_col": "Isolated Columnar Engine",
        "wal": "WAL Delta Only" if lang == "en" else "WAL 델타 전송",
        "page": "8 KB Page Read (LSN)" if lang == "en" else "8 KB 페이지 조회 (LSN)",
        "storage": "STORAGE TIER",
        "lps": "Log Processing Service (LPS)",
        "lps_sub": "Async WAL -> 8 KB Page Materialization" if lang == "en" else "WAL 비동기 적용 · 8 KB 페이지 구체화",
        "colossus": "Colossus Regional Storage",
        "col_sub": "Multi-Zone Sync WAL · Auto-Scale <= 128 TiB" if lang == "en" else "다중 영역 동기 WAL · 최대 128 TiB 자동 확장",
    })
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="470" viewBox="0 0 960 470" role="img" aria-label="AlloyDB Architecture">
{STYLE}
  <rect width="960" height="470" fill="#ffffff"/>

  <!-- Compute Tier -->
  <rect x="32" y="24" width="896" height="202" rx="16" class="surf"/>
  <text x="54" y="50" class="zone">{t['compute']}</text>

  <rect x="54" y="64" width="408" height="144" rx="12" class="card"/>
  <text x="74" y="90" class="lbl">{t['primary']}</text>
  <rect x="74" y="102" width="368" height="26" rx="6" class="surf"/>
  <text x="86" y="119" class="mono">{t['pg_exec']}</text>
  <rect x="74" y="134" width="368" height="26" rx="6" class="surf"/>
  <text x="86" y="151" class="mono">{t['nvme']}</text>
  <rect x="74" y="166" width="368" height="26" rx="6" class="dark"/>
  <text x="86" y="183" class="mono-w">{t['col']}</text>

  <rect x="498" y="64" width="408" height="144" rx="12" class="card"/>
  <text x="518" y="90" class="lbl">{t['readpool']}</text>
  <rect x="518" y="102" width="368" height="26" rx="6" class="surf"/>
  <text x="530" y="119" class="mono">{t['r_pg']}</text>
  <rect x="518" y="134" width="368" height="26" rx="6" class="surf"/>
  <text x="530" y="151" class="mono">{t['r_inv']}</text>
  <rect x="518" y="166" width="368" height="26" rx="6" class="surf2"/>
  <text x="530" y="183" class="mono">{t['r_col']}</text>

  <!-- Arrows -->
  <line x1="258" y1="226" x2="258" y2="274" class="ln"/>
  <rect x="172" y="238" width="172" height="22" rx="6" class="card"/>
  <text x="258" y="253" text-anchor="middle" class="edge">{t['wal']}</text>

  <line x1="702" y1="274" x2="702" y2="226" class="ln-m"/>
  <rect x="604" y="238" width="196" height="22" rx="6" class="card"/>
  <text x="702" y="253" text-anchor="middle" class="edge">{t['page']}</text>

  <!-- Storage Tier -->
  <rect x="32" y="278" width="896" height="168" rx="16" class="surf"/>
  <text x="54" y="304" class="zone">{t['storage']}</text>

  <rect x="54" y="318" width="852" height="52" rx="10" class="card"/>
  <text x="74" y="341" class="lbl">{t['lps']}</text>
  <text x="74" y="359" class="sub">{t['lps_sub']}</text>

  <rect x="54" y="380" width="852" height="52" rx="10" class="dark"/>
  <text x="74" y="403" class="lbl-w">{t['colossus']}</text>
  <text x="74" y="421" class="sub-w">{t['col_sub']}</text>
</svg>
"""


def build_write_path_svg(lang: str) -> str:
    t = esc({
        "l_hdr": "Standard PostgreSQL (Cloud SQL)" if lang == "en" else "표준 PostgreSQL (Cloud SQL)",
        "l1": "XLogInsert() + 8 KB FPI",
        "l2": "BufferSync() Dirty Flush",
        "l3": "PD-SSD IOPS Contention" if lang == "en" else "PD-SSD 디스크 경합",
        "r_hdr": "AlloyDB for PostgreSQL",
        "r1": "WAL Delta Stream Only" if lang == "en" else "WAL 델타만 전송",
        "r2": "Multi-Zone WAL Commit" if lang == "en" else "다중 영역 WAL 커밋",
        "r3": "Async Page Build (LPS)" if lang == "en" else "LPS 비동기 페이지 구체화",
    })
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="290" viewBox="0 0 960 290" role="img" aria-label="Write Path Comparison">
{STYLE}
  <rect width="960" height="290" fill="#ffffff"/>

  <!-- Top Row: Standard PG -->
  <rect x="32" y="24" width="896" height="110" rx="16" class="surf"/>
  <text x="54" y="50" class="zone">{t['l_hdr']}</text>

  <rect x="54" y="64" width="248" height="50" rx="10" class="card"/>
  <text x="178" y="94" text-anchor="middle" class="mono">{t['l1']}</text>

  <line x1="302" y1="89" x2="352" y2="89" class="ln-m"/>

  <rect x="356" y="64" width="248" height="50" rx="10" class="card"/>
  <text x="480" y="94" text-anchor="middle" class="mono">{t['l2']}</text>

  <line x1="604" y1="89" x2="654" y2="89" class="ln-m"/>

  <rect x="658" y="64" width="248" height="50" rx="10" class="surf2"/>
  <text x="782" y="94" text-anchor="middle" class="lbl">{t['l3']}</text>

  <!-- Bottom Row: AlloyDB -->
  <rect x="32" y="154" width="896" height="110" rx="16" class="surf"/>
  <text x="54" y="180" class="zone">{t['r_hdr']}</text>

  <rect x="54" y="194" width="248" height="50" rx="10" class="card"/>
  <text x="178" y="224" text-anchor="middle" class="mono">{t['r1']}</text>

  <line x1="302" y1="219" x2="352" y2="219" class="ln"/>

  <rect x="356" y="194" width="248" height="50" rx="10" class="card"/>
  <text x="480" y="224" text-anchor="middle" class="mono">{t['r2']}</text>

  <line x1="604" y1="219" x2="654" y2="219" class="ln"/>

  <rect x="658" y="194" width="248" height="50" rx="10" class="dark"/>
  <text x="782" y="224" text-anchor="middle" class="lbl-w">{t['r3']}</text>
</svg>
"""


def build_columnar_svg(lang: str) -> str:
    t = esc({
        "sql": "SQL Query",
        "hook": "set_rel_pathlist_hook",
        "row_h": "OLTP / Selective" if lang == "en" else "OLTP · 고선택도",
        "row_b": "B-Tree Index / Seq Scan",
        "col_h": "OLAP · Custom Scan (columnar scan)",
        "c1": "Min/Max Pruning",
        "c2": "SIMD + Bloom Filter",
        "c3": "Heap Delta Merge",
        "out": "Parallel Gather · Hash Join · Aggregate",
    })
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="330" viewBox="0 0 960 330" role="img" aria-label="Columnar Engine Execution Path">
{STYLE}
  <rect width="960" height="330" fill="#ffffff"/>

  <!-- Entry -->
  <rect x="32" y="24" width="180" height="54" rx="12" class="surf"/>
  <text x="122" y="56" text-anchor="middle" class="lbl">{t['sql']}</text>

  <line x1="212" y1="51" x2="262" y2="51" class="ln"/>

  <rect x="266" y="24" width="662" height="54" rx="12" class="surf2"/>
  <text x="597" y="56" text-anchor="middle" class="mono" style="font-size:13.5px;font-weight:600">{t['hook']}</text>

  <!-- Branches -->
  <path d="M 410 78 V 98 H 186 V 116" class="ln-m"/>
  <path d="M 650 78 V 116" class="ln"/>

  <!-- Row Path -->
  <rect x="32" y="120" width="308" height="114" rx="14" class="surf"/>
  <text x="54" y="148" class="zone">{t['row_h']}</text>
  <rect x="54" y="164" width="264" height="48" rx="9" class="card"/>
  <text x="186" y="193" text-anchor="middle" class="mono">{t['row_b']}</text>

  <!-- Columnar Path -->
  <rect x="364" y="120" width="564" height="114" rx="14" class="surf"/>
  <text x="386" y="148" class="zone">{t['col_h']}</text>

  <rect x="386" y="164" width="166" height="48" rx="9" class="card"/>
  <text x="469" y="192" text-anchor="middle" class="mono" style="font-size:11px">{t['c1']}</text>

  <line x1="552" y1="188" x2="568" y2="188" class="ln"/>

  <rect x="572" y="164" width="174" height="48" rx="9" class="dark"/>
  <text x="659" y="192" text-anchor="middle" class="mono-w" style="font-size:11px">{t['c2']}</text>

  <line x1="746" y1="188" x2="762" y2="188" class="ln"/>

  <rect x="766" y="164" width="142" height="48" rx="9" class="card"/>
  <text x="837" y="192" text-anchor="middle" class="mono" style="font-size:10.5px">{t['c3']}</text>

  <!-- Merge -->
  <line x1="186" y1="234" x2="186" y2="262" class="ln-m"/>
  <line x1="650" y1="234" x2="650" y2="262" class="ln"/>

  <rect x="32" y="266" width="896" height="42" rx="10" class="dark"/>
  <text x="480" y="292" text-anchor="middle" class="mono-w">{t['out']}</text>
</svg>
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for lang in ("ko", "en"):
        (out / f"alloydb-architecture-{lang}.svg").write_text(build_architecture_svg(lang), encoding="utf-8")
        (out / f"write-path-comparison-{lang}.svg").write_text(build_write_path_svg(lang), encoding="utf-8")
        (out / f"columnar-engine-flow-{lang}.svg").write_text(build_columnar_svg(lang), encoding="utf-8")
    print(f"Generated 6 minimal architecture SVGs in {out}")


if __name__ == "__main__":
    main()

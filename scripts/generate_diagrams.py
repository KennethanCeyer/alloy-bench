#!/usr/bin/env python3
"""
Generate detailed, diagram-first architecture SVGs matching the blog.sungmin.me visual language.
Soft rounded canvas, crisp hairline group frames with top-edge titles, pure white inner nodes,
smooth curved connectors with open chevron tips, and real PostgreSQL/AlloyDB/Aurora internals.
Outputs paired Light and Dark SVGs for GitHub README adaptation and 2x PNG export.
"""

from pathlib import Path
import argparse
import html

FONT_SANS = "'Plus Jakarta Sans', 'Pretendard', -apple-system, BlinkMacSystemFont, 'Apple SD Gothic Neo', sans-serif"
FONT_MONO = "'Roboto Mono', ui-monospace, SFMono-Regular, Menlo, monospace"


def palette(theme: str) -> dict:
    if theme == "dark":
        return {
            "canvas": "#0d0d0d",
            "canvas_stroke": "#262626",
            "frame_stroke": "#d4d4d8",
            "inner_frame": "#52525b",
            "node_fill": "#171717",
            "node_stroke": "#71717a",
            "ink": "#ffffff",
            "sub": "#a1a1aa",
            "line": "#d4d4d8",
            "line_muted": "#71717a",
        }
    return {
        "canvas": "#f4f4f4",
        "canvas_stroke": "none",
        "frame_stroke": "#101216",
        "inner_frame": "#9ca3af",
        "node_fill": "#ffffff",
        "node_stroke": "#101216",
        "ink": "#101216",
        "sub": "#52525b",
        "line": "#101216",
        "line_muted": "#71717a",
    }


def defs_block(p: dict) -> str:
    return f"""  <defs>
    <marker id="chev" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 2 1.8 L 8 5 L 2 8.2" fill="none" stroke="{p['line']}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
    </marker>
    <marker id="chev-m" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 2 1.8 L 8 5 L 2 8.2" fill="none" stroke="{p['line_muted']}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
    </marker>
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600&amp;family=Roboto+Mono:wght@400;500&amp;display=swap');
      .grp {{ font: 500 14.5px {FONT_SANS}; fill: {p['ink']}; }}
      .subgrp {{ font: 500 12.5px {FONT_SANS}; fill: {p['sub']}; }}
      .lbl {{ font: 500 13.5px {FONT_SANS}; fill: {p['ink']}; }}
      .lbl-sm {{ font: 500 12.5px {FONT_SANS}; fill: {p['ink']}; }}
      .sub {{ font: 400 11.5px {FONT_SANS}; fill: {p['sub']}; }}
      .edge {{ font: 400 12px {FONT_MONO}; fill: {p['ink']}; }}
      .mono {{ font: 500 12.5px {FONT_MONO}; fill: {p['ink']}; }}
      .mono-sm {{ font: 400 11.5px {FONT_MONO}; fill: {p['sub']}; }}
      .frame {{ fill: none; stroke: {p['frame_stroke']}; stroke-width: 1.4; }}
      .frame-in {{ fill: none; stroke: {p['inner_frame']}; stroke-width: 1.15; stroke-dasharray: 4 3; }}
      .node {{ fill: {p['node_fill']}; stroke: {p['node_stroke']}; stroke-width: 1.25; }}
      .ln {{ fill: none; stroke: {p['line']}; stroke-width: 1.4; stroke-linecap: round; stroke-linejoin: round; marker-end: url(#chev); }}
      .ln-m {{ fill: none; stroke: {p['line_muted']}; stroke-width: 1.3; stroke-dasharray: 4 4; stroke-linecap: round; stroke-linejoin: round; marker-end: url(#chev-m); }}
    </style>
  </defs>"""


def canvas_rect(w: int, h: int, p: dict) -> str:
    if p["canvas_stroke"] == "none":
        return f'  <rect width="{w}" height="{h}" rx="20" fill="{p["canvas"]}"/>'
    return f'  <rect x="0.75" y="0.75" width="{w - 1.5}" height="{h - 1.5}" rx="20" fill="{p["canvas"]}" stroke="{p["canvas_stroke"]}" stroke-width="1.5"/>'


def titled_frame(x: int, y: int, w: int, h: int, title: str, title_w: int, p: dict, inner: bool = False) -> str:
    cx = x + w / 2
    tx = cx - title_w / 2
    cls = "frame-in" if inner else "frame"
    tcls = "subgrp" if inner else "grp"
    return "\n".join([
        f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" class="{cls}"/>',
        f'  <rect x="{tx:.1f}" y="{y - 11}" width="{title_w}" height="22" rx="4" fill="{p["canvas"]}"/>',
        f'  <text x="{cx:.1f}" y="{y + 4.5}" text-anchor="middle" class="{tcls}">{html.escape(title)}</text>',
    ])


def build_architecture_svg(theme: str) -> str:
    p = palette(theme)
    w, h = 920, 560
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="780" height="{round(h * 780 / w)}" viewBox="0 0 {w} {h}" role="img" aria-label="AlloyDB Disaggregated Compute and Storage Internals">
{defs_block(p)}
{canvas_rect(w, h, p)}

  <!-- Primary Compute Node -->
{titled_frame(44, 44, 388, 256, "Primary Instance (Compute)", 220, p)}
  <rect x="70" y="76" width="336" height="40" rx="9" class="node"/>
  <text x="238" y="101" text-anchor="middle" class="lbl">PostgreSQL 16 Executor + Planner</text>

  <rect x="70" y="130" width="160" height="44" rx="9" class="node"/>
  <text x="150" y="150" text-anchor="middle" class="lbl-sm">shared_buffers</text>
  <text x="150" y="166" text-anchor="middle" class="sub">8 KB Row Pages</text>

  <rect x="246" y="130" width="160" height="44" rx="9" class="node"/>
  <text x="326" y="150" text-anchor="middle" class="lbl-sm">Columnar Engine</text>
  <text x="326" y="166" text-anchor="middle" class="sub">In-Memory CUs</text>

  <rect x="70" y="188" width="336" height="40" rx="9" class="node"/>
  <text x="238" y="213" text-anchor="middle" class="lbl">NVMe Ultra-Fast Cache (2nd Tier)</text>

  <rect x="70" y="242" width="336" height="40" rx="9" class="node"/>
  <text x="238" y="267" text-anchor="middle" class="mono">Storage Client (WAL Stream / GetPage)</text>

  <!-- LSN Invalidation Stream between Primary and Read Pool -->
  <path d="M 432 152 L 486 152" class="ln-m"/>
  <rect x="434" y="114" width="52" height="32" rx="4" fill="{p['canvas']}"/>
  <text x="460" y="128" text-anchor="middle" class="mono-sm">WAL</text>
  <text x="460" y="142" text-anchor="middle" class="mono-sm">LSN</text>

  <!-- Read Pool Compute Node -->
{titled_frame(488, 44, 388, 256, "Read Pool Nodes (Up to 20)", 220, p)}
  <rect x="514" y="76" width="336" height="40" rx="9" class="node"/>
  <text x="682" y="101" text-anchor="middle" class="lbl">Read-Only SQL + Load Balancer</text>

  <rect x="514" y="130" width="160" height="44" rx="9" class="node"/>
  <text x="594" y="150" text-anchor="middle" class="lbl-sm">shared_buffers</text>
  <text x="594" y="166" text-anchor="middle" class="sub">LSN Invalidation</text>

  <rect x="690" y="130" width="160" height="44" rx="9" class="node"/>
  <text x="770" y="150" text-anchor="middle" class="lbl-sm">Columnar Engine</text>
  <text x="770" y="166" text-anchor="middle" class="sub">Isolated OLAP</text>

  <rect x="514" y="188" width="336" height="40" rx="9" class="node"/>
  <text x="682" y="213" text-anchor="middle" class="lbl">NVMe Ultra-Fast Cache</text>

  <rect x="514" y="242" width="336" height="40" rx="9" class="node"/>
  <text x="682" y="267" text-anchor="middle" class="mono">Shared Storage Read Client</text>

  <!-- Compute <-> Storage Arrows -->
  <path d="M 238 300 L 238 372" class="ln"/>
  <rect x="138" y="324" width="200" height="22" rx="4" fill="{p['canvas']}"/>
  <text x="238" y="339" text-anchor="middle" class="edge">WAL Delta Records (No FPI)</text>

  <path d="M 682 372 L 682 303" class="ln-m"/>
  <rect x="580" y="324" width="204" height="22" rx="4" fill="{p['canvas']}"/>
  <text x="682" y="339" text-anchor="middle" class="edge">GetPage(rel, blkno, LSN)</text>

  <!-- Disaggregated Storage Tier -->
{titled_frame(44, 376, 832, 148, "Database-Aware Intelligent Storage Tier", 304, p)}
  <rect x="70" y="410" width="356" height="90" rx="10" class="node"/>
  <text x="248" y="438" text-anchor="middle" class="lbl">Log Processing Service (LPS)</text>
  <text x="248" y="460" text-anchor="middle" class="sub">Sharded WAL Replay + Async 8 KB Page Build</text>
  <text x="248" y="480" text-anchor="middle" class="mono-sm">Eliminates Primary Checkpoint &amp; FPI Overhead</text>

  <path d="M 426 455 L 490 455" class="ln"/>

  <rect x="494" y="410" width="356" height="90" rx="10" class="node"/>
  <text x="672" y="438" text-anchor="middle" class="lbl">Colossus Regional Storage</text>
  <text x="672" y="460" text-anchor="middle" class="sub">Multi-Zone Sync WAL + Curators / D-Servers</text>
  <text x="672" y="480" text-anchor="middle" class="mono-sm">Continuous Backups &amp; Auto-Scale Storage</text>
</svg>
"""


def build_write_path_svg(theme: str) -> str:
    p = palette(theme)
    w, h = 940, 420
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="780" height="{round(h * 780 / w)}" viewBox="0 0 {w} {h}" role="img" aria-label="Write and Checkpoint Path Internals Comparison">
{defs_block(p)}
{canvas_rect(w, h, p)}

  <!-- Top: Standard PostgreSQL / Cloud SQL -->
{titled_frame(36, 44, 868, 152, "Standard PostgreSQL 16 & Cloud SQL (Local Block Disk)", 400, p)}
  <rect x="58" y="84" width="136" height="58" rx="9" class="node"/>
  <text x="126" y="109" text-anchor="middle" class="lbl-sm">SQL DML</text>
  <text x="126" y="126" text-anchor="middle" class="sub">Dirty Buffer</text>

  <path d="M 194 113 L 222 113" class="ln-m"/>

  <rect x="226" y="84" width="166" height="58" rx="9" class="node"/>
  <text x="309" y="109" text-anchor="middle" class="mono">XLogInsert()</text>
  <text x="309" y="126" text-anchor="middle" class="sub">+ 8 KB FPI Image</text>

  <path d="M 392 113 L 420 113" class="ln-m"/>

  <rect x="424" y="84" width="144" height="58" rx="9" class="node"/>
  <text x="496" y="109" text-anchor="middle" class="lbl-sm">WAL Flush</text>
  <text x="496" y="126" text-anchor="middle" class="sub">fsync() Commit</text>

  <path d="M 568 113 L 596 113" class="ln-m"/>

  <rect x="600" y="84" width="152" height="58" rx="9" class="node"/>
  <text x="676" y="109" text-anchor="middle" class="mono">BufferSync()</text>
  <text x="676" y="126" text-anchor="middle" class="sub">Checkpoint Flush</text>

  <path d="M 752 113 L 778 113" class="ln-m"/>

  <rect x="782" y="84" width="100" height="58" rx="9" class="node"/>
  <text x="832" y="109" text-anchor="middle" class="lbl-sm">PD-SSD</text>
  <text x="832" y="126" text-anchor="middle" class="sub">IOPS Cap</text>

  <text x="470" y="176" text-anchor="middle" class="sub">Compute writes both WAL (with 8 KB FPI) and dirty 8 KB heap pages to attached block disk</text>

  <!-- Bottom: AlloyDB -->
{titled_frame(36, 224, 868, 156, "AlloyDB for PostgreSQL (Database-Aware Log Storage)", 392, p)}
  <rect x="58" y="264" width="136" height="58" rx="9" class="node"/>
  <text x="126" y="289" text-anchor="middle" class="lbl-sm">SQL DML</text>
  <text x="126" y="306" text-anchor="middle" class="sub">Dirty Buffer</text>

  <path d="M 194 293 L 222 293" class="ln"/>

  <rect x="226" y="264" width="174" height="58" rx="9" class="node"/>
  <text x="313" y="289" text-anchor="middle" class="lbl-sm">WAL Delta Only</text>
  <text x="313" y="306" text-anchor="middle" class="sub">Zero 8 KB FPI</text>

  <path d="M 400 293 L 430 293" class="ln"/>

  <rect x="434" y="264" width="186" height="58" rx="9" class="node"/>
  <text x="527" y="289" text-anchor="middle" class="lbl-sm">Multi-Zone Commit</text>
  <text x="527" y="306" text-anchor="middle" class="sub">Durable WAL on Colossus</text>

  <path d="M 620 293 L 652 293" class="ln"/>

  <rect x="656" y="264" width="226" height="58" rx="9" class="node"/>
  <text x="769" y="289" text-anchor="middle" class="lbl-sm">Async LPS Page Build</text>
  <text x="769" y="306" text-anchor="middle" class="sub">Materialize 8 KB Page by LSN</text>

  <text x="470" y="356" text-anchor="middle" class="sub">Compute commits on WAL durability alone; storage tier builds pages asynchronously without checkpoints</text>
</svg>
"""


def build_columnar_svg(theme: str) -> str:
    p = palette(theme)
    w, h = 920, 566
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="780" height="{round(h * 780 / w)}" viewBox="0 0 {w} {h}" role="img" aria-label="AlloyDB Columnar Engine Internals and Execution Path">
{defs_block(p)}
{canvas_rect(w, h, p)}

  <!-- Top Tier: Columnar Population & Storage Layout -->
{titled_frame(44, 42, 832, 134, "In-Memory Column Store Organization (Columnar Units)", 416, p)}
  <rect x="68" y="76" width="166" height="74" rx="9" class="node"/>
  <text x="151" y="106" text-anchor="middle" class="lbl-sm">8 KB Heap Pages</text>
  <text x="151" y="126" text-anchor="middle" class="sub">Row Store Source</text>

  <path d="M 234 113 L 274 113" class="ln"/>

  <rect x="278" y="76" width="194" height="74" rx="9" class="node"/>
  <text x="375" y="106" text-anchor="middle" class="lbl-sm">Auto-Columnarizer</text>
  <text x="375" y="126" text-anchor="middle" class="sub">Blocks Grouped into CUs</text>

  <path d="M 472 113 L 512 113" class="ln"/>

  <rect x="516" y="76" width="336" height="74" rx="9" class="node"/>
  <text x="684" y="102" text-anchor="middle" class="lbl-sm">Columnar Unit (g_columnar_units)</text>
  <text x="684" y="122" text-anchor="middle" class="mono-sm">Dictionary Encoding + Min/Max Zone Maps</text>
  <text x="684" y="139" text-anchor="middle" class="sub">Invalidation Bitmap tracks dirty DML blocks</text>

  <!-- Query Execution Flow -->
  <rect x="370" y="198" width="180" height="40" rx="9" class="node"/>
  <text x="460" y="223" text-anchor="middle" class="lbl">SQL Query</text>

  <path d="M 460 238 L 460 268" class="ln"/>

  <rect x="282" y="272" width="356" height="42" rx="9" class="node"/>
  <text x="460" y="298" text-anchor="middle" class="mono">set_rel_pathlist_hook (Cost Model)</text>

  <!-- Curved Branches -->
  <path d="M 460 314 C 460 342, 186 330, 186 364" class="ln-m"/>
  <path d="M 460 314 C 460 342, 614 330, 614 364" class="ln"/>

  <!-- Row Path -->
{titled_frame(44, 382, 284, 96, "Row Path (High Selectivity)", 204, p)}
  <rect x="70" y="414" width="232" height="44" rx="9" class="node"/>
  <text x="186" y="441" text-anchor="middle" class="lbl-sm">B-Tree Index / Seq Scan</text>

  <!-- Columnar Path -->
{titled_frame(354, 382, 522, 96, "Custom Scan (columnar scan)", 224, p)}
  <rect x="374" y="414" width="144" height="44" rx="9" class="node"/>
  <text x="446" y="441" text-anchor="middle" class="lbl-sm">Zone Map Prune</text>

  <path d="M 518 436 L 540 436" class="ln"/>

  <rect x="544" y="414" width="146" height="44" rx="9" class="node"/>
  <text x="617" y="441" text-anchor="middle" class="lbl-sm">SIMD + Bloom Filter</text>

  <path d="M 690 436 L 712 436" class="ln"/>

  <rect x="716" y="414" width="140" height="44" rx="9" class="node"/>
  <text x="786" y="441" text-anchor="middle" class="lbl-sm">Heap Delta Merge</text>

  <!-- Merge -->
  <path d="M 186 478 C 186 498, 460 488, 460 502" class="ln-m"/>
  <path d="M 614 478 C 614 498, 460 488, 460 502" class="ln"/>

  <rect x="250" y="506" width="420" height="40" rx="9" class="node"/>
  <text x="460" y="531" text-anchor="middle" class="lbl">Parallel Append -> Hash Join / Aggregate</text>
</svg>
"""


def build_engine_comparison_svg(theme: str) -> str:
    p = palette(theme)
    w, h = 960, 444
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="780" height="{round(h * 780 / w)}" viewBox="0 0 {w} {h}" role="img" aria-label="4-Way Architectural Comparison: Vanilla PG, Cloud SQL, AWS Aurora, and AlloyDB">
{defs_block(p)}
{canvas_rect(w, h, p)}

  <!-- 1. Vanilla PG 16 -->
{titled_frame(28, 44, 212, 366, "Vanilla PG 16", 122, p)}
  <rect x="46" y="78" width="176" height="42" rx="9" class="node"/>
  <text x="134" y="104" text-anchor="middle" class="lbl-sm">GCE Compute (VM)</text>

  <rect x="46" y="132" width="176" height="42" rx="9" class="node"/>
  <text x="134" y="158" text-anchor="middle" class="lbl-sm">Row Buffer Pool</text>

  <path d="M 134 174 L 134 224" class="ln-m"/>
  <rect x="66" y="186" width="136" height="22" rx="4" fill="{p['canvas']}"/>
  <text x="134" y="201" text-anchor="middle" class="edge">WAL + 8 KB FPI</text>

  <rect x="46" y="228" width="176" height="44" rx="9" class="node"/>
  <text x="134" y="255" text-anchor="middle" class="lbl-sm">PD-SSD (ext4)</text>

  <text x="134" y="308" text-anchor="middle" class="sub">Self-managed HA</text>
  <text x="134" y="330" text-anchor="middle" class="sub">Checkpointer I/O</text>
  <text x="134" y="352" text-anchor="middle" class="sub">Row scans only</text>
  <text x="134" y="374" text-anchor="middle" class="sub">Full OS control</text>

  <!-- 2. Cloud SQL PG 16 -->
{titled_frame(258, 44, 212, 366, "Cloud SQL PG 16", 142, p)}
  <rect x="276" y="78" width="176" height="42" rx="9" class="node"/>
  <text x="364" y="104" text-anchor="middle" class="lbl-sm">Managed PG VM</text>

  <rect x="276" y="132" width="176" height="42" rx="9" class="node"/>
  <text x="364" y="158" text-anchor="middle" class="lbl-sm">Row Buffer Pool</text>

  <path d="M 364 174 L 364 224" class="ln-m"/>
  <rect x="296" y="186" width="136" height="22" rx="4" fill="{p['canvas']}"/>
  <text x="364" y="201" text-anchor="middle" class="edge">WAL + 8 KB FPI</text>

  <rect x="276" y="228" width="176" height="44" rx="9" class="node"/>
  <text x="364" y="255" text-anchor="middle" class="lbl-sm">Managed PD-SSD</text>

  <text x="364" y="308" text-anchor="middle" class="sub">Managed backups/HA</text>
  <text x="364" y="330" text-anchor="middle" class="sub">Checkpointer I/O</text>
  <text x="364" y="352" text-anchor="middle" class="sub">Row scans only</text>
  <text x="364" y="374" text-anchor="middle" class="sub">Low-RTT simple ops</text>

  <!-- 3. AWS Aurora PG -->
{titled_frame(488, 44, 212, 366, "AWS Aurora PG", 136, p)}
  <rect x="506" y="78" width="176" height="42" rx="9" class="node"/>
  <text x="594" y="104" text-anchor="middle" class="lbl-sm">PG Compute Node</text>

  <rect x="506" y="132" width="176" height="42" rx="9" class="node"/>
  <text x="594" y="158" text-anchor="middle" class="lbl-sm">Row Buffer Pool</text>

  <path d="M 594 174 L 594 224" class="ln"/>
  <rect x="528" y="186" width="132" height="22" rx="4" fill="{p['canvas']}"/>
  <text x="594" y="201" text-anchor="middle" class="edge">WAL (4/6 Quorum)</text>

  <rect x="506" y="228" width="176" height="44" rx="9" class="node"/>
  <text x="594" y="255" text-anchor="middle" class="lbl-sm">6-Way Storage (3 AZ)</text>

  <text x="594" y="308" text-anchor="middle" class="sub">VDL/CPL log state</text>
  <text x="594" y="330" text-anchor="middle" class="sub">Async page build</text>
  <text x="594" y="352" text-anchor="middle" class="sub">Redshift Zero-ETL</text>
  <text x="594" y="374" text-anchor="middle" class="sub">AWS-only service</text>

  <!-- 4. AlloyDB for PG -->
{titled_frame(718, 44, 214, 366, "AlloyDB for PG", 136, p)}
  <rect x="736" y="78" width="178" height="42" rx="9" class="node"/>
  <text x="825" y="104" text-anchor="middle" class="lbl-sm">PG + NVMe Cache</text>

  <rect x="736" y="132" width="178" height="42" rx="9" class="node"/>
  <text x="825" y="158" text-anchor="middle" class="lbl-sm">Row + Columnar</text>

  <path d="M 825 174 L 825 224" class="ln"/>
  <rect x="765" y="186" width="120" height="22" rx="4" fill="{p['canvas']}"/>
  <text x="825" y="201" text-anchor="middle" class="edge">WAL Delta Stream</text>

  <rect x="736" y="228" width="178" height="44" rx="9" class="node"/>
  <text x="825" y="255" text-anchor="middle" class="lbl-sm">LPS + Colossus</text>

  <text x="825" y="308" text-anchor="middle" class="sub">Multi-zone sync WAL</text>
  <text x="825" y="330" text-anchor="middle" class="sub">Async page build</text>
  <text x="825" y="352" text-anchor="middle" class="sub">In-engine SIMD OLAP</text>
  <text x="825" y="374" text-anchor="middle" class="sub">AlloyDB Omni ready</text>
</svg>
"""


def build_testbed_topology_svg(theme: str) -> str:
    p = palette(theme)
    w, h = 920, 412
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="780" height="{round(h * 780 / w)}" viewBox="0 0 {w} {h}" role="img" aria-label="Fair 3-Way GCP Benchmark Testbed Topology">
{defs_block(p)}
{canvas_rect(w, h, p)}

{titled_frame(36, 42, 848, 336, "GCP us-central1 (default VPC, Private IP SSL)", 360, p)}

  <!-- Runner VM -->
  <rect x="64" y="140" width="220" height="140" rx="12" class="node"/>
  <text x="174" y="172" text-anchor="middle" class="lbl">Benchmark Runner VM</text>
  <text x="174" y="196" text-anchor="middle" class="mono-sm">n2-standard-8</text>
  <text x="174" y="218" text-anchor="middle" class="sub">8 vCPU, 32 GB RAM</text>
  <text x="174" y="238" text-anchor="middle" class="sub">pgbench 16 + psycopg2</text>
  <text x="174" y="258" text-anchor="middle" class="sub">1 Target Active at a Time</text>

  <!-- Curved Sequential Connections -->
  <path d="M 284 186 C 344 186, 352 120, 408 120" class="ln"/>
  <path d="M 284 210 L 408 210" class="ln"/>
  <path d="M 284 234 C 344 234, 352 300, 408 300" class="ln"/>

  <!-- Target 1: Vanilla PG 16 -->
  <rect x="412" y="80" width="444" height="80" rx="10" class="node"/>
  <text x="434" y="108" class="lbl">1. Vanilla PostgreSQL 16 (Self-Managed GCE)</text>
  <text x="434" y="130" class="mono-sm">n2-highmem-4 (4 vCPU, 32 GB RAM) + 250 GB PD-SSD</text>
  <text x="434" y="148" class="sub">shared_buffers 8 GB, work_mem 4 MB, max_wal_size 4 GB</text>

  <!-- Target 2: Cloud SQL PG 16 -->
  <rect x="412" y="170" width="444" height="80" rx="10" class="node"/>
  <text x="434" y="198" class="lbl">2. Cloud SQL for PostgreSQL 16 (Enterprise)</text>
  <text x="434" y="220" class="mono-sm">db-custom-4-26624 (4 vCPU, 26 GB RAM) + 250 GB PD-SSD</text>
  <text x="434" y="238" class="sub">shared_buffers 8.5 GB, work_mem 4 MB, Zonal Private IP</text>

  <!-- Target 3: AlloyDB PG 16 -->
  <rect x="412" y="260" width="444" height="80" rx="10" class="node"/>
  <text x="434" y="288" class="lbl">3. AlloyDB for PostgreSQL 16 (Row &amp; Columnar)</text>
  <text x="434" y="310" class="mono-sm">4 vCPU, 32 GB RAM + Colossus &amp; Log Processing Service</text>
  <text x="434" y="328" class="sub">Columnar Engine 8 GB, Row/OS 24 GB, Zonal Private IP</text>
</svg>
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--themes", nargs="+", default=["light", "dark"], choices=["light", "dark"])
    args = parser.parse_args()

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    builders = {
        "alloydb-architecture": build_architecture_svg,
        "write-path-comparison": build_write_path_svg,
        "columnar-engine-flow": build_columnar_svg,
        "engine-comparison": build_engine_comparison_svg,
        "testbed-topology": build_testbed_topology_svg,
    }

    count = 0
    for name, fn in builders.items():
        for theme in args.themes:
            (out / f"{name}_{theme}.svg").write_text(fn(theme), encoding="utf-8")
            count += 1
    print(f"Generated {count} detailed architecture SVGs in {out}")


if __name__ == "__main__":
    main()

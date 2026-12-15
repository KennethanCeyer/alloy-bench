#!/usr/bin/env python3
"""
Generate minimal, airy architecture SVGs matching the blog.sungmin.me diagram style.
Soft rounded canvas, crisp hairline group frames with top-edge titles, clean white inner
nodes, smooth curved connectors with open chevron tips, and short approachable labels.
Supports both Light and Dark themes for GitHub README adaptation and high-DPI PNG export.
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
            "node_fill": "#171717",
            "node_stroke": "#52525b",
            "node_accent_stroke": "#e4e4e7",
            "ink": "#ffffff",
            "sub": "#a1a1aa",
            "line": "#d4d4d8",
            "line_muted": "#71717a",
        }
    return {
        "canvas": "#f4f4f4",
        "canvas_stroke": "none",
        "frame_stroke": "#101216",
        "node_fill": "#ffffff",
        "node_stroke": "#101216",
        "node_accent_stroke": "#101216",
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
      .grp {{ font: 500 15px {FONT_SANS}; fill: {p['ink']}; }}
      .lbl {{ font: 500 14.5px {FONT_SANS}; fill: {p['ink']}; }}
      .sub {{ font: 400 12.5px {FONT_SANS}; fill: {p['sub']}; }}
      .edge {{ font: 400 13px {FONT_SANS}; fill: {p['ink']}; }}
      .mono {{ font: 400 13px {FONT_MONO}; fill: {p['ink']}; }}
      .frame {{ fill: none; stroke: {p['frame_stroke']}; stroke-width: 1.4; }}
      .node {{ fill: {p['node_fill']}; stroke: {p['node_stroke']}; stroke-width: 1.3; }}
      .node-soft {{ fill: {p['node_fill']}; stroke: none; }}
      .ln {{ fill: none; stroke: {p['line']}; stroke-width: 1.45; stroke-linecap: round; stroke-linejoin: round; marker-end: url(#chev); }}
      .ln-m {{ fill: none; stroke: {p['line_muted']}; stroke-width: 1.35; stroke-dasharray: 4 4; stroke-linecap: round; stroke-linejoin: round; marker-end: url(#chev-m); }}
    </style>
  </defs>"""


def canvas_rect(w: int, h: int, p: dict) -> str:
    if p["canvas_stroke"] == "none":
        return f'  <rect width="{w}" height="{h}" rx="20" fill="{p["canvas"]}"/>'
    return f'  <rect x="0.75" y="0.75" width="{w - 1.5}" height="{h - 1.5}" rx="20" fill="{p["canvas"]}" stroke="{p["canvas_stroke"]}" stroke-width="1.5"/>'


def titled_frame(x: int, y: int, w: int, h: int, title: str, title_w: int, p: dict) -> str:
    cx = x + w / 2
    tx = cx - title_w / 2
    return "\n".join([
        f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" class="frame"/>',
        f'  <rect x="{tx:.1f}" y="{y - 12}" width="{title_w}" height="24" rx="4" fill="{p["canvas"]}"/>',
        f'  <text x="{cx:.1f}" y="{y + 5}" text-anchor="middle" class="grp">{html.escape(title)}</text>',
    ])


def build_architecture_svg(theme: str) -> str:
    p = palette(theme)
    w, h = 880, 490
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="780" height="{round(h * 780 / w)}" viewBox="0 0 {w} {h}" role="img" aria-label="AlloyDB Compute and Storage Architecture">
{defs_block(p)}
{canvas_rect(w, h, p)}

  <!-- Primary Compute Node -->
{titled_frame(64, 48, 344, 210, "Primary", 88, p)}
  <rect x="94" y="80" width="284" height="42" rx="9" class="node"/>
  <text x="236" y="106" text-anchor="middle" class="lbl">PostgreSQL 16</text>

  <rect x="94" y="136" width="284" height="42" rx="9" class="node"/>
  <text x="236" y="162" text-anchor="middle" class="lbl">NVMe Cache</text>

  <rect x="94" y="192" width="284" height="42" rx="9" class="node"/>
  <text x="236" y="218" text-anchor="middle" class="lbl">Columnar Engine</text>

  <!-- Read Pool Compute Node -->
{titled_frame(472, 48, 344, 210, "Read Pool", 104, p)}
  <rect x="502" y="80" width="284" height="42" rx="9" class="node"/>
  <text x="644" y="106" text-anchor="middle" class="lbl">Shared Storage Read</text>

  <rect x="502" y="136" width="284" height="42" rx="9" class="node"/>
  <text x="644" y="162" text-anchor="middle" class="lbl">Buffer Invalidation</text>

  <rect x="502" y="192" width="284" height="42" rx="9" class="node"/>
  <text x="644" y="218" text-anchor="middle" class="lbl">Columnar Engine</text>

  <!-- Compute <-> Storage Flow -->
  <path d="M 236 258 L 236 334" class="ln"/>
  <rect x="176" y="282" width="120" height="24" rx="4" fill="{p['canvas']}"/>
  <text x="236" y="299" text-anchor="middle" class="edge">WAL Delta</text>

  <path d="M 644 334 L 644 261" class="ln-m"/>
  <rect x="580" y="282" width="128" height="24" rx="4" fill="{p['canvas']}"/>
  <text x="644" y="299" text-anchor="middle" class="edge">8 KB Page</text>

  <!-- Storage Tier -->
{titled_frame(64, 338, 752, 112, "Storage", 90, p)}
  <rect x="94" y="374" width="320" height="48" rx="9" class="node"/>
  <text x="254" y="403" text-anchor="middle" class="lbl">Log Processing Service</text>

  <path d="M 414 398 L 462 398" class="ln"/>

  <rect x="466" y="374" width="320" height="48" rx="9" class="node"/>
  <text x="626" y="403" text-anchor="middle" class="lbl">Colossus Regional Storage</text>
</svg>
"""


def build_write_path_svg(theme: str) -> str:
    p = palette(theme)
    w, h = 880, 356
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="780" height="{round(h * 780 / w)}" viewBox="0 0 {w} {h}" role="img" aria-label="Write Path Comparison">
{defs_block(p)}
{canvas_rect(w, h, p)}

  <!-- Standard PostgreSQL / Cloud SQL -->
{titled_frame(56, 48, 768, 116, "Cloud SQL (Standard PG)", 212, p)}
  <rect x="86" y="84" width="204" height="50" rx="9" class="node"/>
  <text x="188" y="114" text-anchor="middle" class="lbl">WAL + 8 KB Page</text>

  <path d="M 290 109 L 334 109" class="ln-m"/>

  <rect x="338" y="84" width="204" height="50" rx="9" class="node"/>
  <text x="440" y="114" text-anchor="middle" class="lbl">Checkpoint Flush</text>

  <path d="M 542 109 L 586 109" class="ln-m"/>

  <rect x="590" y="84" width="204" height="50" rx="9" class="node"/>
  <text x="692" y="114" text-anchor="middle" class="lbl">PD-SSD Disk I/O</text>

  <!-- AlloyDB -->
{titled_frame(56, 198, 768, 116, "AlloyDB for PostgreSQL", 206, p)}
  <rect x="86" y="234" width="204" height="50" rx="9" class="node"/>
  <text x="188" y="264" text-anchor="middle" class="lbl">WAL Delta Only</text>

  <path d="M 290 259 L 334 259" class="ln"/>

  <rect x="338" y="234" width="204" height="50" rx="9" class="node"/>
  <text x="440" y="264" text-anchor="middle" class="lbl">Multi-Zone Commit</text>

  <path d="M 542 259 L 586 259" class="ln"/>

  <rect x="590" y="234" width="204" height="50" rx="9" class="node"/>
  <text x="692" y="264" text-anchor="middle" class="lbl">Async Page Build</text>
</svg>
"""


def build_columnar_svg(theme: str) -> str:
    p = palette(theme)
    w, h = 880, 470
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="780" height="{round(h * 780 / w)}" viewBox="0 0 {w} {h}" role="img" aria-label="Columnar Engine Query Path">
{defs_block(p)}
{canvas_rect(w, h, p)}

  <!-- Top Query Entry -->
  <rect x="350" y="32" width="180" height="44" rx="9" class="node"/>
  <text x="440" y="59" text-anchor="middle" class="lbl">SQL Query</text>

  <path d="M 440 76 L 440 110" class="ln"/>

  <rect x="320" y="114" width="240" height="44" rx="9" class="node"/>
  <text x="440" y="141" text-anchor="middle" class="lbl">Cost-Based Planner</text>

  <!-- Smooth Curved Branches landing cleanly above titled frames -->
  <path d="M 440 158 C 440 190, 198 176, 198 220" class="ln-m"/>
  <path d="M 440 158 C 440 190, 608 176, 608 220" class="ln"/>

  <!-- Row Path -->
{titled_frame(56, 240, 284, 114, "Row Path (OLTP)", 152, p)}
  <rect x="86" y="278" width="224" height="48" rx="9" class="node"/>
  <text x="198" y="307" text-anchor="middle" class="lbl">B-Tree / Seq Scan</text>

  <!-- Columnar Path -->
{titled_frame(368, 240, 456, 114, "Columnar Path (OLAP)", 184, p)}
  <rect x="394" y="278" width="120" height="48" rx="9" class="node"/>
  <text x="454" y="307" text-anchor="middle" class="lbl">SIMD Filter</text>

  <path d="M 514 302 L 538 302" class="ln"/>

  <rect x="542" y="278" width="120" height="48" rx="9" class="node"/>
  <text x="602" y="307" text-anchor="middle" class="lbl">Bloom Filter</text>

  <path d="M 662 302 L 686 302" class="ln"/>

  <rect x="690" y="278" width="110" height="48" rx="9" class="node"/>
  <text x="745" y="307" text-anchor="middle" class="lbl">Delta Merge</text>

  <!-- Merge to Output -->
  <path d="M 198 354 C 198 382, 440 368, 440 396" class="ln-m"/>
  <path d="M 608 354 C 608 382, 440 368, 440 396" class="ln"/>

  <rect x="310" y="400" width="260" height="44" rx="9" class="node"/>
  <text x="440" y="427" text-anchor="middle" class="lbl">Join &amp; Aggregation</text>
</svg>
"""


def build_engine_comparison_svg(theme: str) -> str:
    p = palette(theme)
    w, h = 920, 412
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="780" height="{round(h * 780 / w)}" viewBox="0 0 {w} {h}" role="img" aria-label="Architecture Comparison: Cloud SQL, AWS Aurora, and AlloyDB">
{defs_block(p)}
{canvas_rect(w, h, p)}

  <!-- Column 1: Cloud SQL (Standard PG) -->
{titled_frame(36, 48, 260, 326, "Cloud SQL (Standard PG)", 210, p)}
  <rect x="60" y="84" width="212" height="44" rx="9" class="node"/>
  <text x="166" y="111" text-anchor="middle" class="lbl">PostgreSQL Compute</text>

  <rect x="60" y="142" width="212" height="44" rx="9" class="node"/>
  <text x="166" y="169" text-anchor="middle" class="lbl">Row Buffer Pool</text>

  <path d="M 166 186 L 166 238" class="ln-m"/>
  <rect x="104" y="198" width="124" height="22" rx="4" fill="{p['canvas']}"/>
  <text x="166" y="213" text-anchor="middle" class="edge">WAL + 8 KB Page</text>

  <rect x="60" y="242" width="212" height="44" rx="9" class="node"/>
  <text x="166" y="269" text-anchor="middle" class="lbl">PD-SSD Block Disk</text>

  <text x="166" y="324" text-anchor="middle" class="sub">Row-oriented OLTP</text>
  <text x="166" y="346" text-anchor="middle" class="sub">External ETL for OLAP</text>

  <!-- Column 2: AWS Aurora PostgreSQL -->
{titled_frame(330, 48, 260, 326, "AWS Aurora PG", 150, p)}
  <rect x="354" y="84" width="212" height="44" rx="9" class="node"/>
  <text x="460" y="111" text-anchor="middle" class="lbl">PostgreSQL Compute</text>

  <rect x="354" y="142" width="212" height="44" rx="9" class="node"/>
  <text x="460" y="169" text-anchor="middle" class="lbl">Row Buffer Pool</text>

  <path d="M 460 186 L 460 238" class="ln"/>
  <rect x="408" y="198" width="104" height="22" rx="4" fill="{p['canvas']}"/>
  <text x="460" y="213" text-anchor="middle" class="edge">WAL Delta</text>

  <rect x="354" y="242" width="212" height="44" rx="9" class="node"/>
  <text x="460" y="269" text-anchor="middle" class="lbl">Quorum Storage</text>

  <text x="460" y="324" text-anchor="middle" class="sub">Row-oriented OLTP</text>
  <text x="460" y="346" text-anchor="middle" class="sub">Zero-ETL to Redshift</text>

  <!-- Column 3: AlloyDB for PostgreSQL -->
{titled_frame(624, 48, 260, 326, "AlloyDB for PG", 148, p)}
  <rect x="648" y="84" width="212" height="44" rx="9" class="node"/>
  <text x="754" y="111" text-anchor="middle" class="lbl">PostgreSQL + NVMe</text>

  <rect x="648" y="142" width="212" height="44" rx="9" class="node"/>
  <text x="754" y="169" text-anchor="middle" class="lbl">Row + Columnar Engine</text>

  <path d="M 754 186 L 754 238" class="ln"/>
  <rect x="702" y="198" width="104" height="22" rx="4" fill="{p['canvas']}"/>
  <text x="754" y="213" text-anchor="middle" class="edge">WAL Delta</text>

  <rect x="648" y="242" width="212" height="44" rx="9" class="node"/>
  <text x="754" y="269" text-anchor="middle" class="lbl">LPS + Colossus</text>

  <text x="754" y="324" text-anchor="middle" class="sub">Built-in HTAP Columnar</text>
  <text x="754" y="346" text-anchor="middle" class="sub">AlloyDB Omni Portable</text>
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
    }

    count = 0
    for name, fn in builders.items():
        for theme in args.themes:
            (out / f"{name}_{theme}.svg").write_text(fn(theme), encoding="utf-8")
            count += 1
    print(f"Generated {count} minimal architecture SVGs in {out}")


if __name__ == "__main__":
    main()

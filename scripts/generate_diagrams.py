#!/usr/bin/env python3
"""
Generate detailed, diagram-first architecture SVGs matching the blog.sungmin.me visual language.
Soft rounded canvas, crisp hairline group frames with top-edge titles and monochrome product logos,
pure white inner nodes, smooth curved connectors with open chevron tips, and real PostgreSQL/AlloyDB/Aurora internals.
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
            "icon_mid": "#a1a1aa",
            "icon_soft": "#63636b",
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
        "icon_mid": "#52525b",
        "icon_soft": "#a1a1aa",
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


def render_icon(kind: str, x: float, y: float, size: float, p: dict) -> str:
    """Render an authentic monochrome product mark scaled cleanly into a size x size box."""
    ink = p["ink"]
    mid = p["icon_mid"]
    soft = p["icon_soft"]

    if kind == "alloydb":
        s = size / 512.0
        return (
            f'  <g transform="translate({x:.2f},{y:.2f}) scale({s:.6f})" aria-hidden="true">'
            f'<path fill="{soft}" d="M256.2,334.7l-170-87.8-.4-86.9c0-8.8-7.2-16-16-16s-16,7.1-16,16v96.6h0v185.5c0,8.8,7.2,16,16,16s16-7.1,16-16l.4-159.2,162.7,84c.5.3,1.1.5,1.6.7,1.9.7,3.8,1.1,5.7,1.1h0c2.5,0,5-.6,7.3-1.8l27.5-14.2-34.8-18h0Z"/>'
            f'<path fill="{mid}" d="M458.2,256.6h0v-96.6c0-8.8-7.1-16-16-16s-16,7.1-16,16v86.9l-170,87.8-170-87.8-8.7-4.5c-7.8-4.1-17.5-1-21.5,6.9-1.2,2.3-1.8,4.9-1.8,7.3,0,5.8,3.2,11.4,8.7,14.2l23.3,12,162.7,84c.5.3,1.1.5,1.6.7,1.9.7,3.8,1.1,5.7,1.1h0c2.5,0,5-.6,7.3-1.8l27.5-14.2,135.2-69.8v159.2c0,8.8,7.1,16,16,16s16-7.1,16-16v-185.3h0Z"/>'
            f'<path fill="{ink}" d="M256,272c-2.5,0-5-.6-7.3-1.8L62.4,174.1c-5.4-2.8-8.7-8.4-8.7-14.4s3.6-11.6,9-14.2L249,55.3c4.4-2.1,9.5-2.1,13.9,0l186.2,90.1c5.5,2.6,9,8.1,9,14.2s-3.3,11.6-8.7,14.4l-186.2,96.2c-2.3,1.2-4.8,1.8-7.3,1.8h0ZM105.5,160.3l150.5,77.7,150.5-77.7-150.5-72.8-150.5,72.8Z"/>'
            f'<polygon fill="{ink}" points="256 194.5 192 161.8 256 131.5 320 161.8 256 194.5"/>'
            f"</g>"
        )

    if kind == "postgresql":
        s = size / 24.0
        d = (
            "M23.56 14.723a.5.5 0 0 0-.057-.12q-.21-.395-1.007-.231c-1.654.34-2.294.13-2.526-.02"
            "c1.342-2.048 2.445-4.522 3.041-6.83c.272-1.05.798-3.523.122-4.73a1.6 1.6 0 0 0-.15-.236"
            "C21.693.91 19.8.025 17.51.001c-1.495-.016-2.77.346-3.116.479a10 10 0 0 0-.516-.082"
            "a8 8 0 0 0-1.312-.127c-1.182-.019-2.203.264-3.05.84C8.66.79 4.729-.534 2.296 1.19"
            "C.935 2.153.309 3.873.43 6.304c.041.818.507 3.334 1.243 5.744q.69 2.26 1.433 3.582"
            "q.83 1.493 1.714 1.79c.448.148 1.133.143 1.858-.729a56 56 0 0 1 1.945-2.206"
            "c.435.235.906.362 1.39.377v.004a11 11 0 0 0-.247.305c-.339.43-.41.52-1.5.745"
            "c-.31.064-1.134.233-1.146.811a.6.6 0 0 0 .091.327c.227.423.922.61 1.015.633"
            "c1.335.333 2.505.092 3.372-.679c-.017 2.231.077 4.418.345 5.088"
            "c.221.553.762 1.904 2.47 1.904q.375.001.829-.094c1.782-.382 2.556-1.17 2.855-2.906"
            "c.15-.87.402-2.875.539-4.101c.017-.07.036-.12.057-.136c0 0 .07-.048.427.03l.044.007"
            "l.254.022l.015.001c.847.039 1.911-.142 2.531-.43c.644-.3 1.806-1.033 1.595-1.67"
            "M2.37 11.876c-.744-2.435-1.178-4.885-1.212-5.571c-.109-2.172.417-3.683 1.562-4.493"
            "c1.837-1.299 4.84-.54 6.108-.13l-.01.01C6.795 3.734 6.843 7.226 6.85 7.44"
            "c0 .082.006.199.016.36c.034.586.1 1.68-.074 2.918c-.16 1.15.194 2.276.973 3.089"
            "q.12.126.252.237c-.347.371-1.1 1.193-1.903 2.158c-.568.682-.96.551-1.088.508"
            "c-.392-.13-.813-.587-1.239-1.322c-.48-.839-.963-2.032-1.415-3.512"
            "m6.007 5.088a1.6 1.6 0 0 1-.432-.178c.089-.039.237-.09.483-.14"
            "c1.284-.265 1.482-.451 1.915-1a8 8 0 0 1 .367-.443a.4.4 0 0 0 .074-.13"
            "c.17-.151.272-.11.436-.042c.156.065.308.26.37.475c.03.102.062.295-.045.445"
            "c-.904 1.266-2.222 1.25-3.168 1.013m2.094-3.988l-.052.14c-.133.357-.257.689-.334 1.004"
            "c-.667-.002-1.317-.288-1.81-.803c-.628-.655-.913-1.566-.783-2.5"
            "c.183-1.308.116-2.447.08-3.059l-.013-.22c.296-.262 1.666-.996 2.643-.772"
            "c.446.102.718.406.83.928c.585 2.704.078 3.83-.33 4.736a9 9 0 0 0-.23.546"
            "m7.364 4.572q-.024.266-.062.596l-.146.438a.4.4 0 0 0-.018.108"
            "c-.006.475-.054.649-.115.87a4.8 4.8 0 0 0-.18 1.057c-.11 1.414-.878 2.227-2.417 2.556"
            "c-1.515.325-1.784-.496-2.02-1.221a7 7 0 0 0-.078-.227c-.215-.586-.19-1.412-.157-2.555"
            "c.016-.561-.025-1.901-.33-2.646q.006-.44.019-.892a.4.4 0 0 0-.016-.113"
            "a2 2 0 0 0-.044-.208c-.122-.428-.42-.786-.78-.935c-.142-.059-.403-.167-.717-.087"
            "c.067-.276.183-.587.309-.925l.053-.142c.06-.16.134-.325.213-.5"
            "c.426-.948 1.01-2.246.376-5.178c-.237-1.098-1.03-1.634-2.232-1.51"
            "c-.72.075-1.38.366-1.709.532a6 6 0 0 0-.196.104c.092-1.106.439-3.174 1.736-4.482"
            "a4 4 0 0 1 .303-.276a.35.35 0 0 0 .145-.064c.752-.57 1.695-.85 2.802-.833"
            "q.616.01 1.174.081c1.94.355 3.244 1.447 4.036 2.383c.814.962 1.255 1.931 1.431 2.454"
            "c-1.323-.134-2.223.127-2.68.78c-.992 1.418.544 4.172 1.282 5.496"
            "c.135.242.252.452.289.54c.24.583.551.972.778 1.256c.07.087.138.171.189.245"
            "c-.4.116-1.12.383-1.055 1.717a35 35 0 0 1-.084.815c-.046.208-.07.46-.1.766"
            "m.89-1.621c-.04-.832.27-.919.597-1.01l.135-.041a1 1 0 0 0 .134.103"
            "c.57.376 1.583.421 3.007.134c-.202.177-.519.4-.953.601c-.41.19-1.096.333-1.747.364"
            "c-.72.034-1.086-.08-1.173-.151m.57-9.271a7 7 0 0 1-.105 1.001"
            "c-.055.358-.112.728-.127 1.177c-.014.436.04.89.093 1.33c.107.887.216 1.8-.207 2.701"
            "a4 4 0 0 1-.188-.385a8 8 0 0 0-.325-.617c-.616-1.104-2.057-3.69-1.32-4.744"
            "c.38-.543 1.342-.566 2.179-.463m.228 7.013l-.085-.107l-.035-.044"
            "c.726-1.2.584-2.387.457-3.439c-.052-.432-.1-.84-.088-1.222"
            "c.013-.407.066-.755.118-1.092c.064-.415.13-.844.111-1.35a.6.6 0 0 0 .012-.19"
            "c-.046-.486-.6-1.938-1.73-3.253a7.8 7.8 0 0 0-2.688-2.04A9.3 9.3 0 0 1 17.62.746"
            "c2.052.046 3.675.814 4.824 2.283a1 1 0 0 1 .067.1c.723 1.356-.276 6.275-2.987 10.54"
            "m-8.816-6.116c-.025.18-.31.423-.621.423l-.081-.006a.8.8 0 0 1-.506-.315"
            "c-.046-.06-.12-.178-.106-.285a.22.22 0 0 1 .093-.149c.118-.089.352-.122.61-.086"
            "c.316.044.642.193.61.418m7.93-.411c.011.08-.049.2-.153.31a.72.72 0 0 1-.408.223"
            "l-.075.005c-.293 0-.541-.234-.56-.371c-.024-.177.264-.31.56-.352c.298-.042.612.009.636.185"
        )
        return f'  <g transform="translate({x:.2f},{y:.2f}) scale({s:.6f})" aria-hidden="true"><path fill="{ink}" d="{d}"/></g>'

    if kind == "cloudsql":
        s = size / 24.0
        return (
            f'  <g transform="translate({x:.2f},{y:.2f}) scale({s:.6f})" fill-rule="evenodd" aria-hidden="true">'
            f'<path fill="{soft}" d="M4.67 10.44v3.01l7.33 3.9v-3.01zm0 4.65v3.01L12 22v-3.01z"/>'
            f'<path fill="{mid}" d="m12 17.35l7.33-3.9v-3.01L12 14.34zM12 22l7.33-3.9v-3.01L12 18.99z"/>'
            f'<path fill="{ink}" d="M19.33 8.91V5.9L12 2v3.01z"/>'
            f'<path fill="{mid}" d="M12 2L4.67 5.9v3.01L12 5.01z"/>'
            f'<path fill="{soft}" d="M4.67 5.87v3.02l7.33 3.9V9.77z"/>'
            f'<path fill="{ink}" d="m12 12.79l7.33-3.9V5.87L12 9.77z"/>'
            f"</g>"
        )

    if kind == "aurora":
        # Official AWS Aurora database + star glyph (cropped tightly to glyph bounds ~35..221 -> 186)
        s = size / 206.0
        ox = x - 25.0 * s
        oy = y - 25.0 * s
        d = (
            "M144.292 57.744h-9.626v-6.457h9.626V41.6h6.417v9.687h9.625v6.457h-9.625v9.687h-6.417z"
            "m38.502 35.518h-9.625v-6.458h9.625v-9.686h6.418v9.686h9.625v6.458h-9.625v9.687h-6.418z"
            "m-16.71 102.046c-6.128-15.57-20.272-29.803-35.75-35.973c15.478-6.167 29.622-20.4 35.75-35.973"
            "c6.129 15.573 20.272 29.806 35.747 35.973c-15.475 6.17-29.618 20.403-35.747 35.973"
            "m51.507-39.202c-22.569 0-48.298-25.893-48.298-48.605a3.22 3.22 0 0 0-3.209-3.228"
            "a3.22 3.22 0 0 0-3.208 3.228c0 22.712-25.733 48.605-48.302 48.605c-1.771 0-3.209 1.446-3.209 3.229"
            "a3.22 3.22 0 0 0 3.209 3.229c22.569 0 48.302 25.892 48.302 48.607a3.22 3.22 0 0 0 3.208 3.229"
            "a3.22 3.22 0 0 0 3.209-3.229c0-22.715 25.73-48.607 48.298-48.607a3.22 3.22 0 0 0 3.209-3.23"
            "a3.22 3.22 0 0 0-3.209-3.228M41.617 92.49c9.344 6.84 27.498 10.459 44.92 10.459"
            "s35.577-3.62 44.92-10.459v30.927c-4.623 6.186-21.626 12.282-44.278 12.282"
            "c-26.076 0-45.562-8.201-45.562-15.534zm44.92-25.059c27.831 0 44.92 8.463 44.92 14.53"
            "s-17.089 14.53-44.92 14.53s-44.92-8.463-44.92-14.53s17.089-14.53 44.92-14.53"
            "m44.92 121.183c0 7.443-19.216 15.77-44.936 15.77c-25.7 0-44.904-8.327-44.904-15.77v-20.632"
            "c9.459 7.22 27.976 11.042 45.745 11.042c12.356 0 24.305-1.756 33.632-4.946l-2.06-6.116"
            "c-8.682 2.968-19.896 4.605-31.572 4.605c-26.182 0-45.745-8.202-45.745-15.535v-25.898"
            "c9.433 7.206 27.87 11.023 45.562 11.023c18.956 0 35.214-3.93 44.278-10.152v9.69h6.417V81.961"
            "c0-13.632-26.448-20.988-51.337-20.988c-23.875 0-49.123 6.787-51.138 19.374H35.2v108.267"
            "c0 14.436 26.442 22.228 51.321 22.228c24.895 0 51.353-7.792 51.353-22.228v-11.401h-6.417z"
        )
        return f'  <g transform="translate({ox:.2f},{oy:.2f}) scale({s:.6f})" aria-hidden="true"><path fill="{ink}" d="{d}"/></g>'

    if kind == "gcp":
        s = size / 24.0
        d = (
            "M12.19 2.38a9.344 9.344 0 0 0-9.234 6.893c.053-.02-.055.013 0 0"
            "c-3.875 2.551-3.922 8.11-.247 10.941l.006-.007l-.007.03a6.7 6.7 0 0 0 4.077 1.356h5.173"
            "l.03.03h5.192c6.687.053 9.376-8.605 3.835-12.35a9.37 9.37 0 0 0-2.821-4.552l-.043.043"
            "l.006-.05A9.34 9.34 0 0 0 12.19 2.38m-.358 4.146c1.244-.04 2.518.368 3.486 1.15"
            "a5.19 5.19 0 0 1 1.862 4.078v.518c3.53-.07 3.53 5.262 0 5.193h-5.193l-.008.009v-.04H6.785"
            "a2.6 2.6 0 0 1-1.067-.23h.001a2.597 2.597 0 1 1 3.437-3.437l3.013-3.012"
            "A6.75 6.75 0 0 0 8.11 8.24c.018-.01.04-.026.054-.023a5.2 5.2 0 0 1 3.67-1.69z"
        )
        return f'  <g transform="translate({x:.2f},{y:.2f}) scale({s:.6f})" aria-hidden="true"><path fill="{ink}" d="{d}"/></g>'

    if kind == "gce":
        s = size / 24.0
        return (
            f'  <g transform="translate({x:.2f},{y:.2f}) scale({s:.6f})" aria-hidden="true">'
            f'<path fill="{soft}" d="M9 9h6v6H9z"/>'
            f'<path fill="{mid}" d="M11 2h2v4h-2zM7 2h2v4H7zm8 0h2v4h-2z"/>'
            f'<path fill="{ink}" d="M11 18h2v4h-2zm-4 0h2v4H7zm8 0h2v4h-2zm3-5v-2h4v2zm0 4v-2h4v2zm0-8V7h4v2z"/>'
            f'<path fill="{mid}" d="M2 13v-2h4v2zm0 4v-2h4v2zm0-8V7h4v2z"/>'
            f'<path fill="{ink}" d="M5 5v14h14V5Zm12 12H7V7h10Z"/>'
            f'<path fill="{mid}" d="M9 15h6l-3-3z"/>'
            f'<path fill="{ink}" d="m12 12l3 3V9z"/>'
            f"</g>"
        )

    return ""


def canvas_rect(w: int, h: int, p: dict) -> str:
    if p["canvas_stroke"] == "none":
        return f'  <rect width="{w}" height="{h}" rx="20" fill="{p["canvas"]}"/>'
    return f'  <rect x="0.75" y="0.75" width="{w - 1.5}" height="{h - 1.5}" rx="20" fill="{p["canvas"]}" stroke="{p["canvas_stroke"]}" stroke-width="1.5"/>'


def titled_frame(
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    title_w: int,
    p: dict,
    inner: bool = False,
    icons: list[str] | None = None,
) -> str:
    cx = x + w / 2
    tx = cx - title_w / 2
    cls = "frame-in" if inner else "frame"
    tcls = "subgrp" if inner else "grp"
    parts = [
        f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" class="{cls}"/>',
        f'  <rect x="{tx:.1f}" y="{y - 12}" width="{title_w}" height="24" rx="5" fill="{p["canvas"]}"/>',
    ]
    if icons:
        icon_size = 18.0
        icon_gap = 5.0
        text_gap = 7.0
        pad_x = 10.0
        cur_x = tx + pad_x
        iy = y - icon_size / 2.0
        for idx, ic in enumerate(icons):
            parts.append(render_icon(ic, cur_x, iy, icon_size, p))
            cur_x += icon_size + (icon_gap if idx < len(icons) - 1 else text_gap)
        parts.append(f'  <text x="{cur_x:.1f}" y="{y + 5.0}" text-anchor="start" class="{tcls}">{html.escape(title)}</text>')
    else:
        parts.append(f'  <text x="{cx:.1f}" y="{y + 4.5}" text-anchor="middle" class="{tcls}">{html.escape(title)}</text>')
    return "\n".join(parts)


def build_architecture_svg(theme: str) -> str:
    p = palette(theme)
    w, h = 920, 560
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="780" height="{round(h * 780 / w)}" viewBox="0 0 {w} {h}" role="img" aria-label="AlloyDB Disaggregated Compute and Storage Internals">
{defs_block(p)}
{canvas_rect(w, h, p)}

  <!-- Primary Compute Node -->
{titled_frame(44, 44, 388, 256, "Primary Instance (Compute)", 242, p, icons=["alloydb"])}
  <rect x="70" y="76" width="336" height="40" rx="9" class="node"/>
{render_icon("postgresql", 112, 88, 16, p)}
  <text x="135" y="101" text-anchor="start" class="lbl">PostgreSQL 16 Executor + Planner</text>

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
{titled_frame(488, 44, 388, 256, "Read Pool Nodes (Up to 20)", 242, p, icons=["alloydb"])}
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
{titled_frame(44, 376, 832, 148, "Database-Aware Intelligent Storage Tier", 330, p, icons=["gcp"])}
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
{titled_frame(36, 44, 868, 152, "Standard PostgreSQL 16 & Cloud SQL (Local Block Disk)", 460, p, icons=["postgresql", "cloudsql"])}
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
{titled_frame(36, 224, 868, 156, "AlloyDB for PostgreSQL (Database-Aware Log Storage)", 438, p, icons=["alloydb"])}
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
{titled_frame(44, 42, 832, 134, "In-Memory Column Store Organization (Columnar Units)", 424, p, icons=["alloydb"])}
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
{titled_frame(28, 44, 212, 366, "Vanilla PG 16", 136, p, icons=["postgresql"])}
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
{titled_frame(258, 44, 212, 366, "Cloud SQL PG 16", 164, p, icons=["cloudsql"])}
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
{titled_frame(488, 44, 212, 366, "AWS Aurora PG", 152, p, icons=["aurora"])}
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
{titled_frame(718, 44, 214, 366, "AlloyDB for PG", 152, p, icons=["alloydb"])}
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
    w, h = 944, 412
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="780" height="{round(h * 780 / w)}" viewBox="0 0 {w} {h}" role="img" aria-label="Fair 3-Way GCP Benchmark Testbed Topology">
{defs_block(p)}
{canvas_rect(w, h, p)}

{titled_frame(36, 42, 872, 336, "GCP us-central1 (default VPC, Private IP SSL)", 348, p, icons=["gcp"])}

  <!-- Runner VM -->
  <rect x="60" y="128" width="218" height="164" rx="12" class="node"/>
{render_icon("gce", 156, 144, 26, p)}
  <text x="169" y="190" text-anchor="middle" class="lbl">Benchmark Runner VM</text>
  <text x="169" y="212" text-anchor="middle" class="mono-sm">n2-standard-8</text>
  <text x="169" y="233" text-anchor="middle" class="sub">8 vCPU, 32 GB RAM</text>
  <text x="169" y="253" text-anchor="middle" class="sub">pgbench 16 + psycopg2</text>
  <text x="169" y="273" text-anchor="middle" class="sub">1 Target Active at a Time</text>

  <!-- Curved Sequential Connections -->
  <path d="M 278 186 C 334 186, 342 120, 392 120" class="ln"/>
  <path d="M 278 210 L 392 210" class="ln"/>
  <path d="M 278 234 C 334 234, 342 300, 392 300" class="ln"/>

  <!-- Target 1: Vanilla PG 16 -->
  <rect x="396" y="80" width="486" height="80" rx="10" class="node"/>
{render_icon("postgresql", 414, 106, 28, p)}
  <text x="456" y="108" class="lbl">1. Vanilla PostgreSQL 16 (Multi-Zone Sync HA)</text>
  <text x="456" y="130" class="mono-sm">n2-highmem-4 Primary (1-a) + Sync Standby (1-b)</text>
  <text x="456" y="148" class="sub">synchronous_standby_names, max_wal_size 1,504 MB, RTT 0.10 ms</text>

  <!-- Target 2: Cloud SQL PG 16 -->
  <rect x="396" y="170" width="486" height="80" rx="10" class="node"/>
{render_icon("cloudsql", 414, 196, 28, p)}
  <text x="456" y="198" class="lbl">2. Cloud SQL for PostgreSQL 16 (Regional HA)</text>
  <text x="456" y="220" class="mono-sm">db-custom-4-26624 (4 vCPU, 26 GB) + 250 GB Regional PD-SSD</text>
  <text x="456" y="238" class="sub">availability-type=REGIONAL, max_wal_size 1,504 MB, RTT 0.98 ms</text>

  <!-- Target 3: AlloyDB PG 16 -->
  <rect x="396" y="260" width="486" height="80" rx="10" class="node"/>
{render_icon("alloydb", 414, 286, 28, p)}
  <text x="456" y="288" class="lbl">3. AlloyDB for PostgreSQL 16 (Multi-Zone Sync)</text>
  <text x="456" y="310" class="mono-sm">4 vCPU, 32 GB RAM + Colossus Multi-Zone Sync Storage</text>
  <text x="456" y="328" class="sub">Columnar Engine 8 GB, max_wal_size 1,504 MB, RTT 0.14 ms</text>
</svg>
"""


def build_checkpoint_feedback_svg(theme: str) -> str:
    p = palette(theme)
    w, h = 940, 444
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="780" height="{round(h * 780 / w)}" viewBox="0 0 {w} {h}" role="img" aria-label="Checkpoint FPI Feedback Loop vs AlloyDB Flat WAL Stream">
{defs_block(p)}
{canvas_rect(w, h, p)}

  <!-- Left: Standard PG / Cloud SQL Positive Feedback Loop -->
{titled_frame(36, 44, 444, 366, "Block Storage: FPI Checkpoint Feedback Loop", 372, p, icons=["postgresql"])}

  <rect x="76" y="78" width="364" height="48" rx="10" class="node"/>
  <text x="258" y="99" text-anchor="middle" class="lbl-sm">1. Cumulative WAL Hits max_wal_size</text>
  <text x="258" y="116" text-anchor="middle" class="mono-sm">max_wal_size: 1,504 MB (aligned across all 3)</text>

  <path d="M 258 126 L 258 152" class="ln"/>

  <rect x="76" y="156" width="364" height="48" rx="10" class="node"/>
  <text x="258" y="177" text-anchor="middle" class="lbl-sm">2. Forced Checkpoint Flushes Dirty Pages</text>
  <text x="258" y="194" text-anchor="middle" class="mono-sm">CheckPointBuffers -> PD-SSD (773k - 1.13M pages)</text>

  <path d="M 258 204 L 258 230" class="ln"/>

  <rect x="76" y="234" width="364" height="48" rx="10" class="node"/>
  <text x="258" y="255" text-anchor="middle" class="lbl-sm">3. FPI Protection Window Resets Globally</text>
  <text x="258" y="272" text-anchor="middle" class="mono-sm">full_page_writes = on (Guards Torn 8 KB Pages)</text>

  <path d="M 258 282 L 258 308" class="ln"/>

  <rect x="76" y="312" width="364" height="52" rx="10" class="node"/>
  <text x="258" y="334" text-anchor="middle" class="lbl-sm">4. Every First Page Touch Emits 8 KB FPI</text>
  <text x="258" y="352" text-anchor="middle" class="mono-sm">4,503 - 7,946 B/tx -> Next Checkpoint in 16-31s</text>

  <!-- Feedback return arrow on left margin -->
  <path d="M 76 338 C 46 338, 46 102, 72 102" class="ln"/>
  <text x="258" y="392" text-anchor="middle" class="sub">Measured: 9 req ckpt (Cloud SQL) / 5 req ckpt (Vanilla PG)</text>

  <!-- Right: AlloyDB Flat WAL Stream -->
{titled_frame(504, 44, 400, 366, "AlloyDB: Decoupled WAL Delta Stream", 318, p, icons=["alloydb"])}

  <rect x="536" y="78" width="336" height="48" rx="10" class="node"/>
  <text x="704" y="99" text-anchor="middle" class="lbl-sm">1. Transaction Modifies Heap Buffer</text>
  <text x="704" y="116" text-anchor="middle" class="mono-sm">full_page_writes = off (No Block Disk Writes)</text>

  <path d="M 704 126 L 704 152" class="ln"/>

  <rect x="536" y="156" width="336" height="48" rx="10" class="node"/>
  <text x="704" y="177" text-anchor="middle" class="lbl-sm">2. Compact WAL Delta Only (249 B/tx)</text>
  <text x="704" y="194" text-anchor="middle" class="mono-sm">18.1x Less vs Vanilla PG | 31.9x Less vs CSQL</text>

  <path d="M 704 204 L 704 230" class="ln"/>

  <rect x="536" y="234" width="336" height="48" rx="10" class="node"/>
  <text x="704" y="255" text-anchor="middle" class="lbl-sm">3. Multi-Zone Sync Commit on Colossus</text>
  <text x="704" y="272" text-anchor="middle" class="mono-sm">synchronous_commit = on -> Client ACK</text>

  <path d="M 704 282 L 704 308" class="ln-m"/>

  <rect x="536" y="312" width="336" height="52" rx="10" class="node"/>
  <text x="704" y="334" text-anchor="middle" class="lbl-sm">4. Async LPS Builds 8 KB Pages Off-Path</text>
  <text x="704" y="352" text-anchor="middle" class="mono-sm">0 Forced Checkpoints | 19 FPIs | 26 Flushed</text>

  <text x="704" y="392" text-anchor="middle" class="sub">No FPI Burst -> No Checkpoint Feedback Loop</text>
</svg>
"""


def build_heap_vs_columnar_svg(theme: str) -> str:
    p = palette(theme)
    w, h = 940, 444
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="780" height="{round(h * 780 / w)}" viewBox="0 0 {w} {h}" role="img" aria-label="PostgreSQL 8 KB Heap Page vs AlloyDB 1 MB Columnar Unit">
{defs_block(p)}
{canvas_rect(w, h, p)}

  <!-- Left: 8 KB Row Heap Page -->
{titled_frame(36, 44, 424, 366, "PostgreSQL 8 KB Heap Page (NSM)", 292, p, icons=["postgresql"])}

  <rect x="60" y="76" width="376" height="36" rx="8" class="node"/>
  <text x="248" y="99" text-anchor="middle" class="mono-sm">PageHeaderData (24 B) + ItemIdData Pointers</text>

  <rect x="60" y="124" width="376" height="52" rx="8" class="node"/>
  <text x="248" y="145" text-anchor="middle" class="lbl-sm">Row 1 (23 B Header + All 16 Columns)</text>
  <text x="248" y="164" text-anchor="middle" class="mono-sm">id | ord | ship_dt | qty | disc | price | +10 cols</text>

  <rect x="60" y="186" width="376" height="52" rx="8" class="node"/>
  <text x="248" y="207" text-anchor="middle" class="lbl-sm">Row 2 (23 B Header + All 16 Columns)</text>
  <text x="248" y="226" text-anchor="middle" class="mono-sm">id | ord | ship_dt | qty | disc | price | +10 cols</text>

  <rect x="60" y="248" width="376" height="52" rx="8" class="node"/>
  <text x="248" y="269" text-anchor="middle" class="lbl-sm">Row N (10M Rows -> 285,616 Pages)</text>
  <text x="248" y="288" text-anchor="middle" class="mono-sm">Total Heap Footprint: 2,231 MB in RAM/Disk</text>

  <rect x="60" y="318" width="376" height="68" rx="10" class="frame-in"/>
  <text x="248" y="344" text-anchor="middle" class="lbl-sm">Q2 / Q4 Analytical Read Cost</text>
  <text x="248" y="363" text-anchor="middle" class="sub">Reads all 16 columns to filter 3 columns</text>
  <text x="248" y="378" text-anchor="middle" class="mono-sm">285,611 shared buffer hits (2.23 GB scanned)</text>

  <!-- Right: AlloyDB Columnar Unit -->
{titled_frame(484, 44, 420, 366, "AlloyDB Columnar Unit (1 MB CU)", 278, p, icons=["alloydb"])}

  <rect x="508" y="76" width="180" height="44" rx="8" class="node"/>
  <text x="598" y="95" text-anchor="middle" class="lbl-sm">Zone Map</text>
  <text x="598" y="112" text-anchor="middle" class="mono-sm">Min/Max Block Skip</text>

  <rect x="700" y="76" width="180" height="44" rx="8" class="node"/>
  <text x="790" y="95" text-anchor="middle" class="lbl-sm">Invalidation Bitmap</text>
  <text x="790" y="112" text-anchor="middle" class="mono-sm">Dirty Heap Blocks</text>

  <!-- 4 vertical column vectors -->
  <rect x="508" y="136" width="84" height="164" rx="8" class="node"/>
  <text x="550" y="160" text-anchor="middle" class="mono-sm">ship_dt</text>
  <text x="550" y="186" text-anchor="middle" class="sub">Dict ID</text>
  <text x="550" y="208" text-anchor="middle" class="mono-sm">2024-07</text>
  <text x="550" y="230" text-anchor="middle" class="mono-sm">2024-08</text>
  <text x="550" y="252" text-anchor="middle" class="mono-sm">...</text>
  <text x="550" y="282" text-anchor="middle" class="sub">SIMD Scan</text>

  <rect x="604" y="136" width="84" height="164" rx="8" class="node"/>
  <text x="646" y="160" text-anchor="middle" class="mono-sm">quantity</text>
  <text x="646" y="186" text-anchor="middle" class="sub">Packed</text>
  <text x="646" y="208" text-anchor="middle" class="mono-sm">24</text>
  <text x="646" y="230" text-anchor="middle" class="mono-sm">31</text>
  <text x="646" y="252" text-anchor="middle" class="mono-sm">...</text>
  <text x="646" y="282" text-anchor="middle" class="sub">SIMD Scan</text>

  <rect x="700" y="136" width="84" height="164" rx="8" class="node"/>
  <text x="742" y="160" text-anchor="middle" class="mono-sm">discount</text>
  <text x="742" y="186" text-anchor="middle" class="sub">Dict ID</text>
  <text x="742" y="208" text-anchor="middle" class="mono-sm">0.04</text>
  <text x="742" y="230" text-anchor="middle" class="mono-sm">0.06</text>
  <text x="742" y="252" text-anchor="middle" class="mono-sm">...</text>
  <text x="742" y="282" text-anchor="middle" class="sub">SIMD Scan</text>

  <rect x="796" y="136" width="84" height="164" rx="8" class="frame-in"/>
  <text x="838" y="160" text-anchor="middle" class="mono-sm">13 cols</text>
  <text x="838" y="210" text-anchor="middle" class="sub">Not Read</text>
  <text x="838" y="230" text-anchor="middle" class="sub">Skipped</text>
  <text x="838" y="250" text-anchor="middle" class="sub">Zero I/O</text>

  <rect x="508" y="318" width="372" height="68" rx="10" class="node"/>
  <text x="694" y="344" text-anchor="middle" class="lbl-sm">Measured Columnar Compression: 13.6x</text>
  <text x="694" y="363" text-anchor="middle" class="sub">order_lineitems: 2,231 MB -> 164 MB in CU RAM</text>
  <text x="694" y="378" text-anchor="middle" class="mono-sm">Q2: 0 shared buffer hits | 9.34M rows pruned</text>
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
        "checkpoint-feedback-loop": build_checkpoint_feedback_svg,
        "heap-vs-columnar-memory": build_heap_vs_columnar_svg,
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

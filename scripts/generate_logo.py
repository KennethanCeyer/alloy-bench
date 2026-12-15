#!/usr/bin/env python3
"""
Generate Light and Dark monochrome half-block SVG logos for alloy-bench.
Matches the github-docs and design-style developer logo discipline:
pure half-block pictorial emblem + baseline-aligned half-block wordmark in Roboto Mono,
two-tone monochrome palette, zero borders, zero drop shadows, zero scripts.
"""

from pathlib import Path
import argparse

FONT_FAMILY = "'Roboto Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

# Minimalist 3-bar benchmark emblem (pure half-blocks, two-tone monochrome)
EMBLEM_PRIMARY = [
    "            ▄▄▄▄    ",
    "            ████    ",
    "            ████    ",
    "            ████    ",
    "            ████    ",
    "                    ",
]

EMBLEM_SECONDARY = [
    "                    ",
    "                    ",
    "      ▄▄▄▄          ",
    "▄▄▄▄  ████          ",
    "████  ████          ",
    "▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀  ",
]

# Crisp 3-row half-block wordmark: ALLOY (top) and BENCH (bottom)
WORD_TOP = [
    " ▄▀▀▄  █     █     ▄▀▀▄  █   █",
    " █▀▀█  █     █     █  █   ▀▄▀ ",
    " ▀  ▀  ▀▀▀▀  ▀▀▀▀  ▀▄▄▀    █  ",
]

WORD_BOT = [
    " █▀▀▄  █▀▀▀  █▄ █  ▄▀▀▀  █   █",
    " █▀▀▄  █▀▀   █ ▀█  █     █▀▀▀█",
    " █▄▄▀  ▀▀▀▀  ▀  ▀  ▀▄▄▄  ▀   ▀",
]


def build_logo(theme: str) -> str:
    if theme == "dark":
        bg = "#000000"
        ink = "#ffffff"
        sec = "#8c8c8c"
    else:
        bg = "#ffffff"
        ink = "#0a0a0a"
        sec = "#6e6e6e"

    font_size = 16
    row_h = round(font_size * 0.975, 2)  # 15.6px tight vertical fusion

    # Emblem: 6 rows starting at y=36
    emblem_x = 24
    emblem_y0 = 36.0

    # Wordmark: two 3-row bands centered vertically against the 6-row emblem
    # Top band (ALLOY): 3 rows; subtle visual separation (9px) before bottom band (BENCH)
    word_x = 236
    top_y0 = 32.0
    bot_y0 = top_y0 + 3 * row_h + 10.0

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="540" height="140" viewBox="0 0 540 140" role="img" aria-label="alloy-bench logo">',
        "  <style>",
        "    @import url('https://fonts.googleapis.com/css2?family=Roboto+Mono:wght@400;500;700&amp;display=swap');",
        f"    .g {{ font-family: {FONT_FAMILY}; font-size: {font_size}px; font-weight: 500; white-space: pre; }}",
        "  </style>",
        f'  <rect width="540" height="140" fill="{bg}"/>',
    ]

    for i, row in enumerate(EMBLEM_SECONDARY):
        if row.strip():
            y = round(emblem_y0 + i * row_h, 2)
            lines.append(
                f'  <text x="{emblem_x}" y="{y}" class="g" fill="{sec}" xml:space="preserve">{row}</text>'
            )

    for i, row in enumerate(EMBLEM_PRIMARY):
        if row.strip():
            y = round(emblem_y0 + i * row_h, 2)
            lines.append(
                f'  <text x="{emblem_x}" y="{y}" class="g" fill="{ink}" xml:space="preserve">{row}</text>'
            )

    for i, row in enumerate(WORD_TOP):
        y = round(top_y0 + i * row_h, 2)
        lines.append(
            f'  <text x="{word_x}" y="{y}" class="g" fill="{ink}" xml:space="preserve">{row}</text>'
        )

    for i, row in enumerate(WORD_BOT):
        y = round(bot_y0 + i * row_h, 2)
        lines.append(
            f'  <text x="{word_x}" y="{y}" class="g" fill="{sec}" xml:space="preserve">{row}</text>'
        )

    lines.append("</svg>\n")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for theme in ("light", "dark"):
        (out / f"logo_{theme}.svg").write_text(build_logo(theme), encoding="utf-8")
    print(f"Generated logo_light.svg and logo_dark.svg in {out}")


if __name__ == "__main__":
    main()

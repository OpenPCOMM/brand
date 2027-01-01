#!/usr/bin/env python3
"""Build every OpenPCOMM logo file from one set of shapes.

See ../DETAILS.md for the procedure and the design rules.
"""
# SPDX-FileCopyrightText: 2026 OpenPCOMM
# SPDX-License-Identifier: LicenseRef-OpenPCOMM-Brand
# This file contains the artwork. The AGPL does not apply to it. See ../LICENSE-ARTWORK.md.

import argparse
from dataclasses import asdict, dataclass
from functools import partial
from pathlib import Path

from fontTools.ttLib import TTFont

import svg_tools
from svg_tools import (
    add_dark_mode,
    mirrored,
    rasterize,
    ribbon,
    text_path,
    write_windows_icon,
)

SOURCE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = SOURCE_DIR.parent / "logo"
svg = partial(svg_tools.svg, title="OpenPCOMM")

# Mask geometry. The origin is the bridge of the nose, before the tilt.
MASK_TILT = 9
MASK_OUTLINE = (
    "M0-84C-28-84-50-99-88-106C-134-114-176-118-211-135C-219-139-226-133-224-124"
    "C-214-62-190 14-148 55C-124 79-104 92-80 92C-46 92-30 62 0 62"
    "C30 62 46 92 80 92C104 92 124 79 148 55C190 14 214-62 224-124"
    "C226-133 219-139 211-135C176-118 134-114 88-106C50-99 28-84 0-84Z"
)
# The blue half is everything above this S-curve.
MASK_SPLIT = (
    "M-116-145C-102-70-46-82-26-48C-12-24 4-26 20 0C46 42 96 34 124 120L260 120V-145Z"
)
EYE_CENTRES = (-92, 92)
# The left eye. Its outer corner is higher than its inner corner.
EYE_OUTLINE = "M-66-23C-34-37 27-38 52 8C28 32-34 32-66-23Z"


@dataclass(frozen=True)
class Palette:
    """Colours for one logo variant."""

    red: str = "#D92B3A"
    red_shade: str = "#7E1220"
    red_edge: str = "#F0707A"
    blue: str = "#2F4FD8"
    blue_shade: str = "#16277A"
    blue_edge: str = "#7F97F5"
    gold: str = "#E3B04B"
    gold_shade: str = "#A87420"
    teal: str = "#1B6B6B"
    case: str = "#DCD5C6"
    case_shade: str = "#B3AA98"
    screen: str = "#0B1512"
    phosphor: str = "#4BF08A"
    ink: str = "#14202B"


LIGHT = Palette()
# Brighter shapes and lifted shadows keep the outline clear on a dark page.
DARK = Palette(
    red="#EC4050",
    red_shade="#A81F33",
    red_edge="#FF9AA2",
    blue="#4568F2",
    blue_shade="#2C43B8",
    blue_edge="#A3B5FF",
    gold="#F0C264",
    gold_shade="#BD8730",
    teal="#2A8C8A",
    case="#C9C2B3",
    case_shade="#938B7B",
    ink="#F4F1EA",
)
# The mask cut-outs use #000 and #fff, so these colours have six digits.
MONO_LIGHT, MONO_DARK = Palette(ink="#000000"), Palette(ink="#ffffff")


def eyes(palette, prompt=True, depth=True):
    """Draw the eye openings.

    prompt: show ">" and "_" in the openings.
    depth: show the cut edge of the mask material around each opening.
    """
    left, right = EYE_CENTRES
    parts = []
    for x, flip, edge in ((left, "", palette.red_edge), (right, "scale(-1 1)", palette.blue_edge)):
        place = f'transform="translate({x} -10){flip}"'
        if depth:
            # The light comes from above, so it falls on the lower cut edge.
            parts.append(
                f'<path d="{EYE_OUTLINE}" fill="{edge}" {place}/>'
                f'<path d="{EYE_OUTLINE}" fill="{palette.screen}" '
                f'transform="translate({x} -13.5){flip}scale(.95 .84)"/>'
            )
        else:
            parts.append(f'<path d="{EYE_OUTLINE}" fill="{palette.screen}" {place}/>')
    if prompt:
        parts.append(
            f'<path d="M{left - 11} -25L{left + 8} -13.5L{left - 11} -2" fill="none" '
            f'stroke="{palette.phosphor}" stroke-width="8" '
            'stroke-linejoin="round" stroke-linecap="round"/>'
            f'<rect x="{right - 18}" y="-9" width="36" height="8" rx="2" '
            f'fill="{palette.phosphor}"/>'
        )
    return "".join(parts)


def halves(red, blue):
    """Fill the mask outline with two colours that meet at the S-curve."""
    return (
        f'<g clip-path="url(#mask)"><path d="M-235-145H235V110H-235Z" fill="{red}"/>'
        f'<path d="{MASK_SPLIT}" fill="{blue}"/></g>'
    )


def relief():
    """Draw the light and shadow that give the mask its shape.

    All layers are black or white with some transparency. Thus the same
    layers shade the red half and the blue half. The light comes from the
    top left.
    """
    def layer(blur, colour, opacity, body, stroke=0):
        """Group body with one blur, colour and opacity. stroke 0 means fill."""
        paint = (
            f'fill="none" stroke="{colour}" stroke-width="{stroke}" stroke-linecap="round"'
            if stroke else f'fill="{colour}"'
        )
        return f'<g filter="url(#blur{blur})" opacity="{opacity}" {paint}>{body}</g>'

    outline = f'<path d="{MASK_OUTLINE}"/>'
    return '<g clip-path="url(#mask)">' + "".join((
        # The surface curves away at the edge, most of all at the lower right.
        layer(14, "#000", .42, f'<path d="{MASK_OUTLINE}" transform="translate(-7 -9)"/>', 34),
        # Eye sockets, deepest below the brow and next to the nose.
        layer(9, "#000", .42, mirrored("M-170-42C-134-60-64-56-34-10C-32 8-54 12-88 10C-124 8-148-6-158-28Z")),
        # Sides and lower face of the nose.
        layer(5, "#000", .34, mirrored("M-20-28C-21 0-33 20-37 42C-32 56-23 54-15 48C-21 28-11 0-11-28Z")),
        layer(5, "#000", .34, '<path d="M-31 62C-20 44-9 49 0 49C9 49 20 44 31 62L24 78H-24Z"/>'),
        # Brow, cheeks and nose ridge catch the light.
        layer(9, "#fff", .5, mirrored("M-184-92C-146-92-82-90-42-56"), 20),
        layer(9, "#fff", .3, mirrored("M-148 14C-126 44-94 56-68 46"), 20),
        layer(5, "#fff", .42, '<path d="M-2-48C-4-20-4 6-3 28"/>', 9),
        layer(4, "#fff", .5, '<ellipse cx="-3" cy="29" rx="10" ry="7"/>'),
        # Gloss from the main light and a thin line on the top edge.
        layer(4, "#fff", .55, '<path d="M-198-108C-168-102-134-98-106-90"/>', 8),
        layer(1, "#fff", .5, f'<path d="{MASK_OUTLINE}" transform="translate(1.5 3)"/>', 2.5),
        layer(4, "#000", .3, f'<path d="{MASK_OUTLINE}" transform="translate(-2 -3)"/>', 8),
    )) + "</g>"


def mask(palette, prompt=True, depth=True):
    """Draw the two-colour mask around the origin, without the tilt.

    prompt: show the terminal prompt in the eyes.
    depth: add the edge, the relief and the cast shadow. Omit them at small sizes.
    """
    front = halves(palette.red, palette.blue)
    if depth:
        blurs = "".join(
            f'<filter id="blur{size}" filterUnits="userSpaceOnUse" x="-280" y="-190" '
            f'width="560" height="400"><feGaussianBlur stdDeviation="{size}"/></filter>'
            for size in (1, 4, 5, 9, 14)
        )
        # Small steps give the points of the mask a continuous edge.
        edge = "".join(
            f'<g transform="translate({y / 4:g} {y})">'
            f"{halves(palette.red_shade, palette.blue_shade)}</g>"
            for y in (8, 6, 4, 2)
        )
        front = (
            f"{blurs}"
            f'<path d="{MASK_OUTLINE}" transform="translate(9 20)" opacity=".45" filter="url(#blur9)"/>'
            f"{edge}"
            f"{front}{relief()}"
        )
    return (
        f'<clipPath id="mask"><path d="{MASK_OUTLINE}"/></clipPath>'
        + front + eyes(palette, prompt, depth)
    )


def terminal(palette):
    """Draw the display and keyboard that sit behind the mask."""
    # Row widths and colours follow the four base colours of a 3270 display.
    rows = (
        (92, 172, 84, palette.phosphor), (92, 272, 48, "#F2F2F2"),
        (110, 172, 40, "#5B8CFF"), (110, 222, 98, palette.phosphor),
        (128, 172, 64, "#FF5A5F"), (128, 246, 56, "#5B8CFF"),
    )
    text = "".join(
        f'<rect x="{x}" y="{y}" width="{w}" height="8" rx="1.5" fill="{c}"/>'
        for y, x, w, c in rows
    )
    keys = "".join(
        f'<rect x="{x}" y="{y}" width="{w}" height="9" rx="2" fill="{palette.case_shade}"/>'
        for y, x, w in [(396, 152 + 21 * i, 16) for i in range(10)]
        + [(410, 152, 26), (410, 183, 121), (410, 309, 16), (410, 330, 21)]
    )
    return (
        f'<rect x="132" y="52" width="248" height="260" rx="14" fill="{palette.case}"/>'
        f'<path d="M132 298V66a14 14 0 0 1 14-14h8v260h-8a14 14 0 0 1-14-14Z" fill="{palette.case_shade}"/>'
        f'<rect x="154" y="72" width="206" height="220" rx="10" fill="{palette.screen}"/>{text}'
        f'<path d="M146 386H366L378 430H134Z" fill="{palette.case}"/>'
        f'<path d="M134 429.5H378V436a4 4 0 0 1-4 4H138a4 4 0 0 1-4-4Z" fill="{palette.case_shade}"/>{keys}'
    )


def diamond(palette, half=236):
    """Draw the diamond behind the terminal. half: centre-to-corner distance."""
    return (
        f'<path d="M256 {256 - half}L{256 + half} 256L256 {256 + half}L{256 - half} 256Z" '
        f'fill="{palette.teal}" stroke="{palette.teal}" stroke-width="12" stroke-linejoin="round"/>'
    )


def placed_mask(palette, scale=1.0, y=276, **options):
    """Tilt, scale and place the mask on the 512-unit canvas."""
    return (
        f'<g transform="translate(256 {y})rotate({MASK_TILT})scale({scale})">'
        f"{mask(palette, **options)}</g>"
    )


def emblem(palette):
    """Draw the full emblem: diamond, terminal, mask and ribbons."""
    nib = (17, 15)
    left = [
        ((86, 222), (22, 260), (-34, 226), (-12, 170)),
        ((-12, 170), (6, 124), (66, 118), (58, 70)),
        ((58, 70), (52, 38), (22, 30), (-6, 42)),
    ]
    right = [
        ((410, 300), (480, 262), (536, 306), (510, 350)),
        ((510, 350), (490, 386), (436, 402), (446, 446)),
        ((446, 446), (454, 474), (484, 480), (508, 464)),
    ]
    return (
        diamond(palette) + terminal(palette)
        + ribbon(left, nib, palette, tail=(-26, 14))
        + ribbon(right, nib, palette, front_side=-1, tail=(26, -16))
        + placed_mask(palette)
    )


def icon(palette):
    """Draw the application icon: diamond and mask only."""
    return diamond(palette, 240) + placed_mask(palette, .97, 270)


def small_icon(palette):
    """Draw the icon for 32 pixels and less: a level, larger mask."""
    return (
        f'<g transform="translate(256 280)scale(1.12)">'
        f"{mask(palette, prompt=False, depth=False)}</g>"
    )


def mono(palette):
    """Draw the one-colour mask in the ink colour. The eyes and the S-curve are open areas."""
    curve = MASK_SPLIT.split("L260")[0]
    left, right = EYE_CENTRES
    return (
        '<mask id="cut" maskUnits="userSpaceOnUse" x="-235" y="-145" width="470" height="255">'
        f'<path d="{MASK_OUTLINE}" fill="#fff"/>'
        f'<path d="{curve}" fill="none" stroke="#000" stroke-width="13"/>'
        f'<path d="{EYE_OUTLINE}" transform="translate({left} -10)"/>'
        f'<path d="{EYE_OUTLINE}" transform="translate({right} -10)scale(-1 1)"/></mask>'
        f'<g transform="translate(248 274)rotate({MASK_TILT})scale(1.05)">'
        f'<path d="M-235-145H235V110H-235Z" fill="{palette.ink}" mask="url(#cut)"/></g>'
    )


def lockup(palette, font):
    """Draw the emblem with the project name to its right. Return body and width."""
    name, right = text_path("OpenPCOMM", font, 190, 640, 318, palette.ink)
    return emblem(palette) + name, right


def avatar(palette, background):
    """Draw the square avatar. The background makes it clear on all page colours."""
    return (
        f'<path d="M0 0H512V512H0Z" fill="{background}"/>'
        + diamond(palette, 250) + placed_mask(palette, .97, 270)
    )


def write_logo(output, name, draw, view_box, palettes, suffixes=("light", "dark")):
    """Write one logo as an adaptive SVG, and as fixed SVG and PNG files.

    output: the directory for the files.
    name: the file name without the variant or the extension.
    draw: a function that gets a palette and returns the SVG body.
    view_box: (x, y, width, height) in canvas units.
    palettes: the light and dark palettes.
    suffixes: the file name endings of the two fixed variants.
    """
    fixed = [svg(draw(palette), view_box) for palette in palettes]
    for suffix, content in zip(suffixes, fixed):
        (output / f"{name}-{suffix}.svg").write_text(content, encoding="utf-8")
        width = 2048 if view_box[2] > 1024 else 1024
        rasterize(content, width).save(output / f"{name}-{suffix}.png", optimize=True)
    adaptive = add_dark_mode(fixed[0], *(asdict(palette) for palette in palettes))
    (output / f"{name}.svg").write_text(adaptive, encoding="utf-8")


def build(output):
    """Write all logo files to the output directory."""
    output.mkdir(parents=True, exist_ok=True)
    font = TTFont(SOURCE_DIR / "LibreBodoni-Medium.woff2")
    square, wide = (0, 0, 512, 512), (-48, -12, 608, 536)
    right = lockup(LIGHT, font)[1]
    full, one_colour = (LIGHT, DARK), (MONO_LIGHT, MONO_DARK)

    write_logo(output, "openpcomm-emblem", emblem, wide, full)
    write_logo(output, "openpcomm-icon", icon, square, full)
    write_logo(output, "openpcomm-icon-small", small_icon, square, full)
    write_logo(output, "openpcomm-mono", mono, square, one_colour, ("black", "white"))
    write_logo(
        output, "openpcomm-lockup", lambda palette: lockup(palette, font)[0],
        (-48, -12, right + 72, 536), full,
    )
    rasterize(svg(avatar(DARK, LIGHT.teal), square), 1024).save(
        output / "openpcomm-avatar.png", optimize=True
    )
    write_windows_icon(
        svg(small_icon(LIGHT), square), svg(icon(LIGHT), square), output / "openpcomm.ico"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT_DIR)
    build(parser.parse_args().output)

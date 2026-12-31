#!/usr/bin/env python3
"""Build every OpenPCOMM logo file from one set of shapes.

See ../DETAILS.md for the procedure and the design rules.
"""

import argparse
import io
import math
from dataclasses import dataclass
from pathlib import Path

import resvg_py
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import Image

SOURCE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = SOURCE_DIR.parent / "logo"
ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)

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


def lerp(a, b, t):
    """Return the point at fraction t between points a and b."""
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def split_bezier(curve, t):
    """Split a cubic Bezier at t. Return the two cubic Beziers."""
    p0, p1, p2, p3 = curve
    a, b, c = lerp(p0, p1, t), lerp(p1, p2, t), lerp(p2, p3, t)
    d, e = lerp(a, b, t), lerp(b, c, t)
    mid = lerp(d, e, t)
    return (p0, a, d, mid), (mid, e, c, p3)


def fold_parameters(curve, nib):
    """Return the sorted t values where the curve is parallel to the nib.

    curve: four control points of a cubic Bezier.
    nib: the (x, y) vector that gives the ribbon its width.
    """
    # Cross product of the nib with each leg of the derivative's control polygon.
    legs = [
        (q[0] - p[0]) * nib[1] - (q[1] - p[1]) * nib[0]
        for p, q in zip(curve, curve[1:])
    ]
    a = legs[0] - 2 * legs[1] + legs[2]
    b = 2 * (legs[1] - legs[0])
    c = legs[0]
    if abs(a) < 1e-9:
        roots = [-c / b] if abs(b) > 1e-9 else []
    else:
        disc = b * b - 4 * a * c
        if disc < 0:
            return []
        roots = [(-b + s * math.sqrt(disc)) / (2 * a) for s in (-1, 1)]
    return sorted(t for t in roots if 0.001 < t < 0.999)


def tail_path(end, direction, nib):
    """Return the path data for the notched end of a ribbon.

    end: the ribbon-edge point where the tail starts.
    direction: the (x, y) vector from the start of the tail to its tips.
    nib: the same width vector that the ribbon uses.
    """
    (x, y), (dx, dy), (nx, ny) = end, direction, nib
    return (
        f"M{x:.1f} {y:.1f}l{dx} {dy}L{x + nx / 2 + dx * .45:.1f} "
        f"{y + ny / 2 + dy * .45:.1f}L{x + nx + dx:.1f} {y + ny + dy:.1f}l{-dx} {-dy}Z"
    )


def ribbon(curves, nib, palette, front_side=1, tail=(0, 0)):
    """Draw a flat ribbon that shows its dark side after each fold.

    curves: a list of joined cubic Beziers for one edge of the ribbon.
    nib: the (x, y) vector from that edge to the other edge.
    palette: supplies the front and back colours.
    front_side: 1 or -1. Selects the side of the ribbon that is light.
    tail: the (x, y) vector from the last point to the tips of the notched end.
    """
    front, back = [], []
    for curve in curves:
        pieces, start = [], 0.0
        for t in fold_parameters(curve, nib):
            head, curve = split_bezier(curve, (t - start) / (1 - start))
            pieces.append(head)
            start = t
        pieces.append(curve)
        for p0, p1, p2, p3 in pieces:
            q0, q1, q2, q3 = ((x + nib[0], y + nib[1]) for x, y in (p0, p1, p2, p3))
            path = "M{}C{} {} {}L{}C{} {} {}Z".format(
                *(f"{x:.1f} {y:.1f}" for x, y in (p0, p1, p2, p3, q3, q2, q1, q0))
            )
            chord = (p3[0] - p0[0]) * nib[1] - (p3[1] - p0[1]) * nib[0]
            side = front if chord * front_side > 0 else back
            side.append(path)
    side.append(tail_path(curves[-1][-1], tail, nib))
    # The thin stroke closes the hairline gaps between adjacent pieces.
    return "".join(
        f'<path d="{"".join(paths)}" fill="{fill}" stroke="{fill}" stroke-width=".6"/>'
        for paths, fill in ((back, palette.gold_shade), (front, palette.gold))
        if paths
    )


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


def mirrored(path):
    """Return SVG for a path and its mirror image about the nose."""
    return f'<path d="{path}"/><path d="{path}" transform="scale(-1 1)"/>'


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


def mono(colour):
    """Draw the one-colour mask. The eyes and the S-curve are open areas."""
    curve = MASK_SPLIT.split("L260")[0]
    left, right = EYE_CENTRES
    return (
        '<mask id="cut" maskUnits="userSpaceOnUse" x="-235" y="-145" width="470" height="255">'
        f'<path d="{MASK_OUTLINE}" fill="#fff"/>'
        f'<path d="{curve}" fill="none" stroke="#000" stroke-width="13"/>'
        f'<path d="{EYE_OUTLINE}" transform="translate({left} -10)"/>'
        f'<path d="{EYE_OUTLINE}" transform="translate({right} -10)scale(-1 1)"/></mask>'
        f'<g transform="translate(248 274)rotate({MASK_TILT})scale(1.05)">'
        f'<path d="M-235-145H235V110H-235Z" fill="{colour}" mask="url(#cut)"/></g>'
    )


def text_path(text, font, size, x, y, fill):
    """Convert text to an outline path, so that no font is necessary to show it.

    font: an open TTFont.
    size: the font size in canvas units.
    x, y: the left end of the baseline.
    Return the SVG element and the right edge of the text.
    """
    glyphs, names, scale = font.getGlyphSet(), font.getBestCmap(), size / font["head"].unitsPerEm
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}")
    bounds = BoundsPen(glyphs)
    for char in text:
        glyph = glyphs[names[ord(char)]]
        for target in (pen, bounds):
            glyph.draw(TransformPen(target, (scale, 0, 0, -scale, x, y)))
        x += glyph.width * scale
    return f'<path d="{pen.getCommands()}" fill="{fill}"/>', bounds.bounds[2]


def lockup(palette, font):
    """Draw the emblem with the project name to its right. Return body and width."""
    name, right = text_path("OpenPCOMM", font, 190, 640, 318, palette.ink)
    return emblem(palette) + name, right


def svg(body, view_box, title="OpenPCOMM"):
    """Put body in a complete SVG document. view_box: (x, y, width, height)."""
    box = " ".join(f"{v:g}" for v in view_box)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}" role="img" '
        f'aria-label="{title}"><title>{title}</title>{body}</svg>\n'
    )


def rasterize(content, width):
    """Return a transparent Pillow image of SVG text at the given pixel width."""
    data = resvg_py.svg_to_bytes(svg_string=content, width=width)
    return Image.open(io.BytesIO(bytes(data))).convert("RGBA")


def write_windows_icon(files, path):
    """Write a multi-size .ico file. Sizes to 32 pixels use the small icon.

    files: the SVG text of each logo file, by name.
    path: the .ico file to write.
    """
    images = [
        rasterize(files["openpcomm-icon-small" if size <= 32 else "openpcomm-icon"], size)
        for size in ICO_SIZES
    ]
    images[-1].save(
        path, sizes=[image.size for image in images], append_images=images[:-1]
    )


def build(output):
    """Write all SVG, PNG and ICO files to the output directory."""
    output.mkdir(parents=True, exist_ok=True)
    light, dark = Palette(), Palette(ink="#F4F1EA")
    font = TTFont(SOURCE_DIR / "LibreBodoni-Medium.woff2")
    square, wide = (0, 0, 512, 512), (-48, -12, 608, 536)
    files = {
        "openpcomm-emblem": svg(emblem(light), wide),
        "openpcomm-icon": svg(icon(light), square),
        "openpcomm-icon-small": svg(small_icon(light), square),
        "openpcomm-mono-black": svg(mono("#000"), square),
        "openpcomm-mono-white": svg(mono("#fff"), square),
    }
    for suffix, palette in (("light", light), ("dark", dark)):
        body, right = lockup(palette, font)
        files[f"openpcomm-lockup-{suffix}"] = svg(body, (-48, -12, right + 72, 536))
    for name, content in files.items():
        (output / f"{name}.svg").write_text(content, encoding="utf-8")
        width = 2048 if "lockup" in name else 1024
        rasterize(content, width).save(output / f"{name}.png", optimize=True)
    write_windows_icon(files, output / "openpcomm.ico")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT_DIR)
    build(parser.parse_args().output)

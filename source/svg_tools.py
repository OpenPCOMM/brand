"""Drawing and export tools for SVG logos. This module contains no artwork."""
# SPDX-FileCopyrightText: 2026 OpenPCOMM
# SPDX-License-Identifier: AGPL-3.0-only

import io
import math

import resvg_py
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from PIL import Image

ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)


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


def mirrored(path):
    """Return SVG for a path and its mirror image about the nose."""
    return f'<path d="{path}"/><path d="{path}" transform="scale(-1 1)"/>'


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


def svg(body, view_box, title):
    """Put body in a complete SVG document. view_box: (x, y, width, height)."""
    box = " ".join(f"{v:g}" for v in view_box)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}" role="img" '
        f'aria-label="{title}"><title>{title}</title>{body}</svg>\n'
    )


def add_dark_mode(content, light, dark):
    """Return SVG text that changes colours when the viewer uses dark mode.

    The fill and stroke attributes keep the light colours. Thus a program
    that does not support the media query shows the light logo.

    content: a complete SVG document that uses the light colours.
    light, dark: the colours of each mode, by name.
    """
    rules = "".join(
        f'svg [{attribute}="{light[name]}"]{{{attribute}:{dark[name]}}}'
        for name in light
        for attribute in ("fill", "stroke")
        if light[name] != dark[name] and f'{attribute}="{light[name]}"' in content
    )
    style = f"<style>@media (prefers-color-scheme:dark){{{rules}}}</style>"
    return content.replace("</title>", f"</title>{style}", 1)


def rasterize(content, width):
    """Return a transparent Pillow image of SVG text at the given pixel width."""
    data = resvg_py.svg_to_bytes(svg_string=content, width=width)
    return Image.open(io.BytesIO(bytes(data))).convert("RGBA")


def write_windows_icon(small, large, path):
    """Write a multi-size .ico file. Sizes to 32 pixels use the small icon.

    small, large: the SVG text of the small icon and the usual icon.
    path: the .ico file to write.
    """
    images = [rasterize(small if size <= 32 else large, size) for size in ICO_SIZES]
    images[-1].save(
        path, sizes=[image.size for image in images], append_images=images[:-1]
    )

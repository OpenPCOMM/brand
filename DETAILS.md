# Logo details

## Colours

| Part | Main | Shade | Cut edge of the eye |
| --- | --- | --- | --- |
| Mask, left | `#D92B3A` | `#7E1220` | `#F0707A` |
| Mask, right | `#2F4FD8` | `#16277A` | `#7F97F5` |
| Ribbon | `#E3B04B` | `#A87420` | None |
| Diamond | `#1B6B6B` | None | None |
| Terminal case | `#DCD5C6` | `#B3AA98` | None |
| Screen and eyes | `#0B1512` | None | None |
| Prompt | `#4BF08A` | None | None |
| Name on a light background | `#14202B` | None | None |
| Name on a dark background | `#F4F1EA` | None | None |

## Depth

The light comes from the top left. The `relief` function adds black and white layers
with some transparency, so the same layers shade the two halves of the mask. The small
icon and the one-colour marks are flat, because the relief is not clear on them.

SVG blur filters make the soft shadows. If a program does not support these filters,
use the PNG file.

## Rules

- Use the small icon at 32 pixels or less.
- Do not change the colours, the angle or the proportions.
- Do not add the IBM logo or its striped letters.

## Build the files

Do not edit the files in `logo/`. The script `source/build_logo.py` makes them.

1. Install Python 3.10 or later.
2. Install the packages: `pip install -r source/requirements.txt`
3. Change the shapes or the `Palette` class in `source/build_logo.py`. The file
   `source/svg_tools.py` contains the general drawing and export functions.
4. Run the script: `python source/build_logo.py`
5. Examine the new files in `logo/`.
6. Commit the script and the new files together.

## Font

The name uses Libre Bodoni Medium. The script converts the letters to outlines, so
the logo does not need the font. The SIL Open Font License applies to the font. See
`source/LibreBodoni-LICENSE.txt`.

## Licenses

| Files | License |
| --- | --- |
| `logo/`, `source/build_logo.py` | `LICENSE-ARTWORK.md` |
| `source/svg_tools.py` and all other files | `LICENSE` (AGPL-3.0-only) |
| `source/LibreBodoni-Medium.woff2` | `source/LibreBodoni-LICENSE.txt` |

Do not put shapes or colours of the logo in `source/svg_tools.py`. The AGPL lets other
persons change and share that file.

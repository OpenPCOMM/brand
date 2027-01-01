# Logo details

## Light colours

| Part | Main | Shade | Cut edge of the eye |
| --- | --- | --- | --- |
| Mask, left | `#D92B3A` | `#7E1220` | `#F0707A` |
| Mask, right | `#2F4FD8` | `#16277A` | `#7F97F5` |
| Ribbon | `#E3B04B` | `#A87420` | None |
| Diamond | `#1B6B6B` | None | None |
| Terminal case | `#DCD5C6` | `#B3AA98` | None |
| Screen and eyes | `#0B1512` | None | None |
| Prompt | `#4BF08A` | None | None |
| Name | `#14202B` | None | None |

## Dark colours

| Part | Main | Shade | Cut edge of the eye |
| --- | --- | --- | --- |
| Mask, left | `#EC4050` | `#A81F33` | `#FF9AA2` |
| Mask, right | `#4568F2` | `#2C43B8` | `#A3B5FF` |
| Ribbon | `#F0C264` | `#BD8730` | None |
| Diamond | `#2A8C8A` | None | None |
| Terminal case | `#C9C2B3` | `#938B7B` | None |
| Name | `#F4F1EA` | None | None |

The screen, the eyes and the prompt do not change.

## Dark mode

| File | Behaviour |
| --- | --- |
| `name.svg` | Uses `prefers-color-scheme` to select the colours |
| `name-light.svg`, `name-light.png` | Always light |
| `name-dark.svg`, `name-dark.png` | Always dark |

An adaptive file obeys the browser or the operating system. It does not obey a theme
switch on the page. If a page has its own theme switch, use the two fixed files. GitHub
is an example. Use this code in a GitHub README file:

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="logo/openpcomm-lockup-dark.svg">
  <img src="logo/openpcomm-lockup-light.svg" alt="OpenPCOMM" width="640">
</picture>
```

A program that does not support `prefers-color-scheme` shows the light colours.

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

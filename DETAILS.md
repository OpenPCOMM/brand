# Logo details

## Colours

| Part | Main | Shade |
| --- | --- | --- |
| Mask, left | `#D92B3A` | `#A91B2C` |
| Mask, right | `#2F4FD8` | `#1F36A6` |
| Ribbon | `#E3B04B` | `#A87420` |
| Diamond | `#1B6B6B` | None |
| Terminal case | `#DCD5C6` | `#B3AA98` |
| Screen and eyes | `#0B1512` | None |
| Prompt | `#4BF08A` | None |
| Name on a light background | `#14202B` | None |
| Name on a dark background | `#F4F1EA` | None |

## Rules

- Use the small icon at 32 pixels or less.
- Do not change the colours, the angle or the proportions.
- Do not add the IBM logo or its striped letters.

## Build the files

Do not edit the files in `logo/`. The script `source/build_logo.py` makes them.

1. Install Python 3.10 or later.
2. Install the packages: `pip install -r source/requirements.txt`
3. Change the shapes or the `Palette` class in `source/build_logo.py`.
4. Run the script: `python source/build_logo.py`
5. Examine the new files in `logo/`.
6. Commit the script and the new files together.

## Font

The name uses Libre Bodoni Medium. The script converts the letters to outlines, so
the logo does not need the font. The SIL Open Font License applies to the font. See
`source/LibreBodoni-LICENSE.txt`.

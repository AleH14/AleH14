"""The shared look of the profile art: colours, the block grid, lettering and the builder.

Standard library only, so the scheduled workflow can run it without installing anything.
The outlines in lettering.json come from Routed Gothic by Darren Embry, under the SIL Open
Font License in lettering-LICENSE.md.
"""
import json
import pathlib
from typing import NamedTuple

WIDTH, LEFT = 846, 54   # GitHub shows a profile README 846px wide on desktop
CELL, PITCH = 11, 14    # one block, and one block plus its gap
WEEKS, DAYS = 53, 7     # a year on GitHub
RIGHT = LEFT + WEEKS * PITCH - (PITCH - CELL)

START, REST = LEFT - 20, 812    # where a builder sets off and where they stop
REACH = 12                      # the hammer lands this far ahead of the feet

PANEL = "#1B2A63"
COLOURS = {
    "w": "#F5F7FF",  # chalk
    "l": "#BAC8F9",  # light blue
    "m": "#8AA0E8",  # mid blue
    "d": "#5B76CC",  # denim
    "n": "#101B45",  # night, for details on light parts
    "y": "#F7C416",  # hard hat
    "o": "#F0641E",  # safety vest
    "e": "#FFF0B8",  # reflective stripe
    "s": "#E0A77A",  # skin
    "t": "#C98B3C",  # tan leather and timber
    "g": "#5DBB75",  # leaf
}

# 5x7 block letters. Add a letter here to use it in the header.
LETTERS = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "Á": ("...#.", "..#..", ".###.", "#...#", "#####", "#...#", "#...#"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "J": ("....#", "....#", "....#", "....#", "....#", "#...#", ".###."),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "N": ("#...#", "#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
}

FACE = (
    "...yyyyyyy...",
    "...yyyyyyy...",
    "..yyyyyyyyy..",
    "...sssssss...",
    "...ssnsnss...",
    "...sssssss...",
    "...sstttss...",
    "..ooooooooo..",
)

# The builder, one letter per pixel ('.' is empty). Letters are keys of COLOURS.
BUILDER = {
    "walk": (
        "...yyyyyyy.",
        "...yyyyyyy.",
        "..yyyyyyyyy",
        "...ssssss..",
        "...ssssns..",
        "...ssssss..",
        "...ssssss..",
        "...oooooo..",
        "wwwoooooo..",
        "wwweeeeee..",
        "...oooooo..",
        "...oooooo..",
    ),
    "left foot down": (
        "...dd..dd..",
        "...dd..dd..",
        "...dd..dd..",
        "...dd..ttt.",
        "...ttt.....",
    ),
    "right foot down": (
        "...dd..dd..",
        "...dd..dd..",
        "...dd..dd..",
        "...ttt.dd..",
        ".......ttt.",
    ),
    "hammer": (
        "..lll",
        "..lll",
        "...t.",
        "...t.",
        "...t.",
        "...t.",
        "mmms.",
    ),
    "stand": FACE + (
        ".mooooooooo..",
        ".meeeeeeeee..",
        ".mooooooooo..",
        ".mooooooooo..",
        ".s.ddddddd...",
        "...ddd.ddd...",
        "...ddd.ddd...",
        "...ddd.ddd...",
        "..tttt.tttt..",
    ),
    "raised arm": (
        "..ss",
        "..ss",
        "..s.",
        ".mm.",
        ".mm.",
        "mm..",
        "mm..",
    ),
    "sit": FACE + (
        ".mooooooooom.",
        ".meeeeeeeeems",
        ".mooooooooo..",
        ".mooooooooo..",
        ".sddddddddd..",
        "...ddd.ddd...",
        "...ddd.ddd...",
        "...ddd.ddd...",
        "...ddd.ddd...",
        "..tttt.tttt..",
    ),
    "cup": (
        "www.",
        "wwww",
        "www.",
    ),
}
PIXEL = 2                       # screen pixels per builder pixel
HEIGHT = 17 * PIXEL             # hat to boots
SEAT = 13 * PIXEL               # hat to the plank when sitting


class Glyph(NamedTuple):
    advance: int
    left: int
    right: int
    path: str


_font = json.loads((pathlib.Path(__file__).parent / "lettering.json").read_text(encoding="utf-8"))
EM = _font["em"]


def glyph(ch):
    if ch not in _font["glyphs"]:
        raise ValueError(f"lettering.json has no outline for {ch!r}")
    return Glyph(*_font["glyphs"][ch])


def lettering_width(text, size):
    """Width of the ink itself, without the blank space a font keeps around letters."""
    first, last = glyph(text[0]), glyph(text[-1])
    advance = sum(glyph(ch).advance for ch in text)
    return (advance - first.left - (last.advance - last.right)) * size / EM


def lettering(text, x, y, size, colour="w", anchor="start"):
    """Drawing-office lettering as outlines, so it looks the same on every device."""
    width, scale = lettering_width(text, size), size / EM
    left = x - {"start": 0, "middle": width / 2, "end": width}[anchor]
    start = left - glyph(text[0]).left * scale
    letters, pen = [], 0
    for ch in text:
        if glyph(ch).path:
            letters.append(f'<path transform="translate({pen})" d="{glyph(ch).path}"/>')
        pen += glyph(ch).advance
    return (
        f'<g fill="{COLOURS[colour]}" transform="translate({start:.2f} {y:g}) scale({scale:.5f} {-scale:.5f})">'
        + "".join(letters) + "</g>"
    )


def word_cells(word):
    """The blocks that spell `word`, as (column, row). Letters are 5 wide with 1 column between."""
    cells = []
    for i, ch in enumerate(word):
        if ch not in LETTERS:
            raise ValueError(f"LETTERS has no drawing for {ch!r}")
        for row, line in enumerate(LETTERS[ch]):
            cells += [(i * 6 + col, row) for col, mark in enumerate(line) if mark == "#"]
    return sorted(cells)


def block(col, row, top, attributes=""):
    """One block of the grid whose first row starts at `top`."""
    x, y = LEFT + col * PITCH, top + row * PITCH
    return f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" {attributes}/>'


def reached(col):
    """How far along the walk, from 0 to 1, the hammer gets to column `col`."""
    return (LEFT + col * PITCH + CELL / 2 - REACH - START) / (REST - START)


def floor(y, colour, thickness):
    """Something to walk on, from one edge of the sheet to the other."""
    return f'<rect y="{y}" width="{WIDTH}" height="{thickness}" fill="{COLOURS[colour]}"/>'


def sprite(art, px=PIXEL, x=0, y=0):
    """Draw a pixel map. Neighbouring pixels of one colour become a single rect."""
    rects = []
    for row, line in enumerate(art):
        col = 0
        while col < len(line):
            run = len(line) - col - len(line[col:].lstrip(line[col]))
            if line[col] != ".":
                rects.append(
                    f'<rect x="{x + col * px:g}" y="{y + row * px:g}" width="{run * px:g}" height="{px:g}" '
                    f'fill="{COLOURS[line[col]]}"/>'
                )
            col += run
    return "".join(rects)


def walker():
    """The builder walking right and hammering. The origin is the ground between the feet."""
    x, y = -6 * PIXEL, -HEIGHT
    legs = y + len(BUILDER["walk"]) * PIXEL
    return (
        '<g class="bob" shape-rendering="crispEdges">'
        f'<g class="left">{sprite(BUILDER["left foot down"], x=x, y=legs)}</g>'
        f'<g class="right">{sprite(BUILDER["right foot down"], x=x, y=legs)}</g>'
        f'{sprite(BUILDER["walk"], x=x, y=y)}'
        f'<g class="arm">{sprite(BUILDER["hammer"], x=2 * PIXEL, y=-15 * PIXEL)}</g>'
        "</g>"
    )


def waver():
    """The builder facing you with one arm up. The origin is the ground between the feet."""
    x, y = -6.5 * PIXEL, -HEIGHT
    return (
        '<g shape-rendering="crispEdges">'
        f'<g class="hello">{sprite(BUILDER["raised arm"], x=x + 11 * PIXEL, y=y + PIXEL)}</g>'
        f'{sprite(BUILDER["stand"], x=x, y=y)}</g>'
    )


def sitter():
    """The builder on a coffee break. The origin is the top of whatever they sit on."""
    x, y = -6.5 * PIXEL, -SEAT
    steam = "".join(
        f'<rect class="steam" style="--puff:{i}" x="{x + col * PIXEL:g}" y="{y + row * PIXEL:g}" '
        f'width="{PIXEL}" height="{PIXEL}" fill="{COLOURS["l"]}"/>'
        for i, (col, row) in enumerate(((14, 5), (13, 4), (14, 3)))
    )
    return (
        '<g shape-rendering="crispEdges">'
        f'{sprite(BUILDER["sit"], x=x, y=y)}{sprite(BUILDER["cup"], x=x + 13 * PIXEL, y=y + 7 * PIXEL)}{steam}</g>'
    )


# Everything moves only through these rules, so without animation the art shows its finished state.
BUILDER_CSS = """
.right{opacity:0}
.left{animation:left .36s steps(1) infinite}.right{animation:right .36s steps(1) infinite}
@keyframes left{0%{opacity:1}50%{opacity:0}}@keyframes right{0%{opacity:0}50%{opacity:1}}
.bob{animation:bob .36s steps(1) infinite}@keyframes bob{50%{transform:translateY(-2px)}}
.arm{transform-origin:4px -17px;animation:swing .36s ease-in-out infinite}
@keyframes swing{0%,100%{transform:rotate(-20deg)}50%{transform:rotate(55deg)}}
"""

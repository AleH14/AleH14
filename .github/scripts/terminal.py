"""The shared look of the profile art: a terminal window, its lettering and the pixel-art builder.

Standard library only, so the scheduled workflow can run it without installing anything.
The outlines in lettering.json come from Monaspace Krypton by GitHub, under the SIL Open
Font License in lettering-LICENSE.md.
"""
import json
import pathlib
from typing import NamedTuple


class Screen(NamedTuple):
    """Every terminal is drawn twice, so the text is easy to read on a computer and on a phone."""
    width: int      # of the drawing
    left: int       # margin on each side
    size: float     # of the text
    pitch: int      # one block of the name plus its gap


WIDE = Screen(846, 36, 20, 7)       # GitHub shows a profile README 846px wide on desktop
PHONE = Screen(400, 20, 15.5, 6)
BAR = 37                            # height of the title bar

PANEL = "#1B2A63"
COLOURS = {
    "w": "#F5F7FF",  # chalk
    "l": "#BAC8F9",  # light blue
    "m": "#8AA0E8",  # mid blue
    "d": "#5B76CC",  # denim
    "n": "#101B45",  # night, for details on light parts
    "y": "#F7C416",  # hard hat, and whatever deserves attention
    "o": "#F0641E",  # safety vest
    "e": "#FFF0B8",  # reflective stripe
    "s": "#E0A77A",  # skin
    "a": "#8D5A3B",
    "c": "#F1C9A5",
    "k": "#B97A50",
    "t": "#C98B3C",  # tan leather and timber
    "g": "#5DBB75",  # leaf
}

# 5x7 block letters. Add a letter here to use it in the header.
LETTERS = {
    " ": ("..",) * 7,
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
    "lowered arm": ("m", "m", "m", "m", "s"),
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

# What the teammates wear: hat, vest and skin.
OUTFITS = ("wms", "lga", "gdc", "olk", "mos", "wga", "lmc", "gok", "ols", "mda")


# --- Lettering --------------------------------------------------------------------------------

_font = json.loads((pathlib.Path(__file__).parent / "lettering.json").read_text(encoding="utf-8"))
EM = _font["em"]
ADVANCE = _font["advance"] / EM     # every letter is this wide, relative to the text size


def lettering(text, x, y, size, colour="w"):
    """Terminal text as outlines, so it looks the same on every device."""
    letters = []
    for i, ch in enumerate(text):
        if ch not in _font["glyphs"]:
            raise ValueError(f"lettering.json has no outline for {ch!r}")
        if _font["glyphs"][ch]:
            letters.append(f'<path transform="translate({i * _font["advance"]})" d="{_font["glyphs"][ch]}"/>')
    scale = size / EM
    return (
        f'<g fill="{COLOURS[colour]}" transform="translate({x:.2f} {y:g}) scale({scale:.5f} {-scale:.5f})">'
        + "".join(letters) + "</g>"
    )


def word_cells(words):
    """The blocks that spell `words`, as (column, row), with one empty column between letters."""
    cells, left = [], 0
    for ch in words:
        if ch not in LETTERS:
            raise ValueError(f"LETTERS has no drawing for {ch!r}")
        for row, line in enumerate(LETTERS[ch]):
            cells += [(left + col, row) for col, mark in enumerate(line) if mark == "#"]
        left += len(LETTERS[ch][0]) + 1
    return sorted(cells)


# --- The window and its prompt ----------------------------------------------------------------

# Everything moves only through CSS, so without animation the art shows its finished state.
BASE_CSS = """
.cursor{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}
@keyframes hidden{from,to{visibility:hidden}}@keyframes shown{from,to{visibility:visible}}
"""
STILL_CSS = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def window(width, height, name, spoken, body, css=""):
    """A terminal window. `spoken` is what screen readers say, `name` goes on the title bar."""
    buttons = "".join(
        f'<rect x="{16 + 17 * i}" y="13" width="11" height="11" rx="2" fill="{COLOURS[colour]}"/>' for i, colour in enumerate("oyg")
    )
    title = lettering(name, (width - len(name) * 14 * ADVANCE) / 2, 23.5, 14, "l")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height:g}" viewBox="0 0 {width} {height:g}" role="img" aria-labelledby="t">
<title id="t">{spoken}</title>
<style>{BASE_CSS}{css}{STILL_CSS}</style>
<rect width="{width}" height="{height:g}" rx="8" fill="{PANEL}"/>
<path d="M0 {BAR}V8a8 8 0 0 1 8-8H{width - 8}a8 8 0 0 1 8 8V{BAR}Z" fill="#2A3B7E"/>
{buttons}{title}
{body}
</svg>
'''


def prompt(x, y, size):
    """The chevron that waits for a command."""
    column, tall = size * ADVANCE, size * .36
    return (
        f'<path d="M{x + column * .22:.1f} {y - 2 * tall:.1f}L{x + column * .86:.1f} {y - tall:.1f}L{x + column * .22:.1f} {y:.1f}" fill="none" '
        f'stroke="{COLOURS["y"]}" stroke-width="{size * .13:.1f}" stroke-linecap="round" stroke-linejoin="round"/>'
    )


# --- Typing -----------------------------------------------------------------------------------

TYPE, HOLD, RUB, PAUSE = 0.055, 3, 0.02, 0.5    # seconds: per letter, finished, per letter rubbed out, before typing


class Turn(NamedTuple):
    """The moments of one command, in seconds."""
    starts: float
    types: float
    typed: float
    goes: float
    gone: float


def schedule(commands):
    """When each command appears, gets typed and gets rubbed out. The next one starts right after."""
    turns, now = [], 0
    for command in commands:
        types = now + PAUSE
        typed = types + TYPE * len(command)
        goes = typed + HOLD
        turns.append(Turn(now, types, typed, goes, goes + RUB * len(command)))
        now = turns[-1].gone
    return turns


def curtain(command, x, y, size, name):
    """Hides the part of a command that is not typed yet. The cursor sits on its edge."""
    column = size * ADVANCE
    return (
        f'<g class="{name}"><rect x="{x:.1f}" y="{y - size:g}" width="{len(command) * column + 4:.1f}" height="{size * 1.35:.1f}" fill="{PANEL}"/>'
        f'<rect class="cursor" x="{x + 1:.1f}" y="{y - size * .86:.1f}" width="{column - 2:.1f}" height="{size * 1.1:.1f}" fill="{COLOURS["l"]}"/></g>'
    )


def console(commands, x, y, size, begins):
    """A prompt line where `commands` get typed one after another, forever. Returns the drawing and its CSS."""
    turns, column = schedule(commands), size * ADVANCE
    loop = turns[-1].gone
    at = lambda seconds: f"{100 * seconds / loop:.2f}%"
    drawing, css = [], []
    for k, (command, turn) in enumerate(zip(commands, turns)):
        drawing.append(f'<g class="command-{k}">{lettering(command, x, y, size)}{curtain(command, x, y, size, f"typed-{k}")}</g>')
        steps, end = f"animation-timing-function:steps({len(command)})", f"transform:translateX({len(command) * column:.1f}px)"
        css.append(
            f".command-{k}{{{'' if k == 0 else 'opacity:0;'}animation:command-{k} {loop:.2f}s steps(1) {begins}s infinite}}"
            f"@keyframes command-{k}{{0%{{opacity:{int(k == 0)}}}{at(turn.starts)}{{opacity:1}}{at(turn.gone)}{{opacity:0}}}}"
            f".typed-{k}{{{end};animation:typed-{k} {loop:.2f}s {begins}s infinite}}"
            f"@keyframes typed-{k}{{0%,{at(turn.types)}{{transform:none;{steps}}}{at(turn.typed)},{at(turn.goes)}{{{end};{steps}}}{at(turn.gone)},to{{transform:none}}}}"
        )
    return "".join(drawing), "\n".join(css)


# --- The builder ------------------------------------------------------------------------------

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


def floor(y, width):
    """Something to stand on, from one edge of the window to the other."""
    return f'<rect y="{y:g}" width="{width}" height="2" fill="{COLOURS["d"]}"/>'


def walker():
    """The builder walking right with a hammer. The origin is the ground between the feet."""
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


def person(outfit="yos", arms=("raised",)):
    """Somebody facing you. The origin is the ground between the feet.
    Each of the `arms` is a group of its own, so CSS can wave it or swap one for the other."""
    x, y, wear = -6.5 * PIXEL, -HEIGHT, str.maketrans("yos", outfit)
    dressed = lambda name, **place: sprite([line.translate(wear) for line in BUILDER[name]], **place)
    rows = {"raised": 1, "lowered": 8}
    sleeves = "".join(f'<g class="{arm}">{dressed(f"{arm} arm", x=x + 11 * PIXEL, y=y + rows[arm] * PIXEL)}</g>' for arm in arms)
    return f'<g shape-rendering="crispEdges">{sleeves}{dressed("stand", x=x, y=y)}</g>'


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


def stride(seconds):
    """CSS for the walker's legs. One step with each foot takes `seconds`."""
    return f""".right{{opacity:0}}
.left{{animation:left {seconds}s steps(1) infinite}}.right{{animation:right {seconds}s steps(1) infinite}}
@keyframes left{{0%{{opacity:1}}50%{{opacity:0}}}}@keyframes right{{0%{{opacity:0}}50%{{opacity:1}}}}
.bob{{animation:bob {seconds}s steps(1) infinite}}@keyframes bob{{50%{{transform:translateY(-2px)}}}}
"""

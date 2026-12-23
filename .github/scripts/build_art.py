"""Draw the still art of the profile: the header, the project icons and the tool plates.

Usage: python build_art.py        (writes everything into assets/)
The calendar at the bottom of the profile is drawn by build_contributions.py.
The paths in logos.json come from Simple Icons, which are in the public domain (CC0).
"""
import json
import math
import pathlib

from blueprint import (
    BUILDER_CSS, CELL, COLOURS, DAYS, LEFT, PANEL, PITCH, REST, RIGHT, START, WIDTH,
    block, floor, lettering, lettering_width, reached, sitter, sprite, walker, waver, word_cells,
)

ROOT = pathlib.Path(__file__).resolve().parents[2]
LOGOS = json.loads((pathlib.Path(__file__).parent / "logos.json").read_text(encoding="utf-8"))

# --- Header -----------------------------------------------------------------------------------

NAME = ("ALEJANDRO", "HERNÁNDEZ")
ROLE, PLACE = "Computer Science Engineer", "El Salvador"

SHEET = 350                                   # height of the header
TOPS = (46, 172)                              # first row of each word, a whole number of blocks apart
WALL = DAYS * PITCH - (PITCH - CELL)          # height of a word
FLOORS = tuple(top + WALL + 8 for top in TOPS)

SETS_OFF, WALK = (0.5, 1.1), 4.8              # seconds

TINTS = (COLOURS["w"], "#E4EAFF", COLOURS["w"], COLOURS["w"], "#D2DBFD")

HEADER_CSS = BUILDER_CSS + """
.left,.right,.bob,.arm{animation-iteration-count:17}
.plan{fill:none;stroke:#8AA0E8;stroke-opacity:.8}
.laid{animation:lay .45s cubic-bezier(.3,1.6,.5,1) backwards}
@keyframes lay{from{opacity:0;transform:translateY(-10px)}}
.walk{visibility:hidden;animation:cross linear backwards,shown linear backwards}
.rest{animation:hidden linear backwards}
@keyframes cross{from{transform:translateX(%dpx)}to{transform:translateX(%dpx)}}
@keyframes shown{from,to{visibility:visible}}@keyframes hidden{from,to{visibility:hidden}}
.hello{transform-origin:10px -17px;animation:hello .45s ease-in-out 6s 6 alternate}
@keyframes hello{to{transform:rotate(24deg)}}
.steam{opacity:.8;animation:steam 1.8s linear 6 backwards;animation-delay:calc(5.4s + var(--puff)*.5s)}
@keyframes steam{from{opacity:0;transform:translateY(3px)}40%%{opacity:.9}to{opacity:0;transform:translateY(-4px)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
""" % (START, REST)


def lay_time(col, row, sets_off):
    """When a block drops in: as the hammer reaches its column, bottom row first."""
    return sets_off + WALK * reached(col) + 0.05 * (DAYS - 1 - row)


def measure(length, label):
    """A dimension line from a technical drawing: ticks at both ends, the measure in the middle."""
    middle, gap = length / 2, lettering_width(label, 12) / 2 + 8
    return (
        f'<path d="M.5-4V4M0 .5H{middle - gap:.1f}M{middle + gap:.1f} .5H{length}M{length - .5}-4V4" '
        f'fill="none" stroke="{COLOURS["d"]}"/>' + lettering(label, middle, 5, 12, "m", "middle")
    )


def header():
    wall, crew = [], []
    for word, top, sets_off in zip(NAME, TOPS, SETS_OFF):
        wall.append(f'<rect x="{LEFT}" y="{top}" width="{RIGHT - LEFT}" height="{WALL}" fill="url(#year)"/>')
        for col, row in word_cells(word):
            tint = TINTS[(col * 7 + row * row * 3) % len(TINTS)]
            wall.append(block(col, row, top, 'class="plan"'))
            wall.append(block(col, row, top, (
                f'class="laid" fill="{tint}" style="animation-delay:{lay_time(col, row, sets_off):.2f}s"'
            )))
    for y, sets_off, resting in zip(FLOORS, SETS_OFF, (sitter(), waver())):
        done = sets_off + WALK
        crew.append(
            f'<g transform="translate(0 {y})">'
            f'<g class="walk" style="animation-delay:{sets_off}s,0s;animation-duration:{WALK}s,{done}s">{walker()}</g>'
            f'<g class="rest" style="animation-duration:{done}s"><g transform="translate({REST} 0)">{resting}</g></g>'
            "</g>"
        )
    plank, ground = FLOORS
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{SHEET}" viewBox="0 0 {WIDTH} {SHEET}" role="img" aria-labelledby="t d">
<title id="t">Alejandro Hernández, {ROLE}, {PLACE}</title>
<desc id="d">On a blueprint, two pixel-art builders lay the blocks that spell Alejandro Hernández. When the name is finished, one waves and the other has a coffee.</desc>
<style>{HEADER_CSS}</style>
<defs><pattern id="year" x="{LEFT}" y="{TOPS[0]}" width="{PITCH}" height="{PITCH}" patternUnits="userSpaceOnUse"><rect width="{CELL}" height="{CELL}" rx="2" fill="#fff" fill-opacity=".055"/></pattern></defs>
<rect width="{WIDTH}" height="{SHEET}" rx="6" fill="{PANEL}"/>
<g transform="translate({LEFT} 24)">{measure(RIGHT - LEFT, "53 weeks")}</g>
<g transform="translate(16 {TOPS[0] + WALL}) rotate(-90)">{measure(WALL, "7 days")}</g>
{"".join(wall)}
<path d="M12 {plank}V{ground}M{WIDTH - 12} {plank}V{ground}" stroke="{COLOURS["d"]}" stroke-width="2"/>
{floor(plank, "t", 4)}{floor(ground, "m", 2)}
{"".join(crew)}
{lettering(ROLE, LEFT, ground + 44, 32)}
{lettering(PLACE, RIGHT, ground + 44, 32, "l", "end")}
</svg>
'''


# --- Project icons ----------------------------------------------------------------------------

PROJECTS = {
    "nutrivision": (
        "ww............ww",
        "w..............w",
        ".........gg.....",
        "........ggg.....",
        ".......tg.......",
        "....ooot.ooo....",
        "...oooooooooo...",
        "...oeeooooooo...",
        "...oeoooooooo...",
        "...oooooooooo...",
        "...oooooooooo...",
        "...oooooooooo...",
        "....oooooooo....",
        ".....oo..oo.....",
        "w..............w",
        "ww............ww",
    ),
    "galaxy": (
        "................",
        ".............w..",
        ".....llll.......",
        "....lmmmml......",
        "...lm....ml.....",
        "..m....yy.ml.d..",
        "..m...yyyyll..d.",
        ".m....ywwy.l..m.",
        ".m..l.ywwy....m.",
        ".d..llyyyy...m..",
        "..d.lm.yy....m..",
        ".....lm....ml...",
        "......lmmmml....",
        ".......llll.....",
        "..w.............",
        "................",
    ),
    "library": (
        "................",
        "................",
        "....www.........",
        "....www..lll....",
        ".ooowww..lll....",
        ".oeowwwyylll....",
        ".oeonnnyylllmmm.",
        ".oeowwwyynnnmmm.",
        ".ooowwwnnlllmwm.",
        ".ooowwwyylllmwm.",
        ".ooowwwyylllmwm.",
        ".ooonnnyynnnmmm.",
        ".ooowwwyylllmmm.",
        "tttttttttttttttt",
        ".t............t.",
        "................",
    ),
    "toolkit": (
        "................",
        "................",
        ".....llllll.....",
        "....ll....ll....",
        "....ll....ll....",
        ".oooooooooooooo.",
        "oooooooooooooooo",
        "oooooooooooooooo",
        "nnnnnnyyyynnnnnn",
        "oooooooyyooooooo",
        "oooooooooooooooo",
        "oooooooooooooooo",
        "oooooooooooooooo",
        ".oooooooooooooo.",
        "................",
        "................",
    ),
    "shield": (
        "................",
        ".......ww.......",
        ".....wwddww.....",
        "..wwwddddddwww..",
        "..wddddddddddw..",
        "..wddddyyddddw..",
        "..wdddyyyydddw..",
        "..wdddyyyydddw..",
        "..wddddyyddddw..",
        "...wdddyydddw...",
        "...wdddyydddw...",
        "....wddddddw....",
        ".....wddddw.....",
        "......wddw......",
        ".......ww.......",
        "................",
    ),
    "medicine": (
        "................",
        "..........ooo...",
        "........oooooo..",
        ".......oooeeooo.",
        "......oooooeooo.",
        ".....woooooeooo.",
        "....wwwooooooo..",
        "...wwwwooooooo..",
        "..wwwwwwooooo...",
        "..wwwwwwwwoo....",
        ".wwwwwwwwww.....",
        ".wlwwwwww.......",
        ".wllwwwww.......",
        "..wllwww........",
        "...www..........",
        "................",
    ),
}


def icon(art):
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="72" height="72" viewBox="0 0 72 72">'
        f'<rect width="72" height="72" rx="6" fill="{PANEL}"/>'
        f'<g shape-rendering="crispEdges">{sprite(art, px=4, x=4, y=4)}</g></svg>\n'
    )


# --- Tool plates ------------------------------------------------------------------------------

LABEL_X, LABEL_SIZE = 33, 15
TOOLS = (       # (name in logos.json, what the plate says)
    ("python", "Python"), ("pytorch", "PyTorch"), ("tensorflow", "TensorFlow"),
    ("scikitlearn", "scikit-learn"), ("opencv", "OpenCV"), ("pandas", "pandas"),
    ("javascript", "JavaScript"), ("typescript", "TypeScript"), ("react", "React"),
    ("nextdotjs", "Next.js"), ("nodedotjs", "Node.js"),
    ("kotlin", "Kotlin"), ("android", "Android"), ("dotnet", "C#"), ("openjdk", "Java"), ("cplusplus", "C++"),
    ("postgresql", "PostgreSQL"), ("mysql", "MySQL"), ("mongodb", "MongoDB"),
    ("docker", "Docker"), ("linux", "Linux"), ("git", "Git"),
)


def plate(logo, label):
    width = math.ceil(LABEL_X + lettering_width(label, LABEL_SIZE) + 11)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="30" viewBox="0 0 {width} 30">'
        f'<rect width="{width}" height="30" rx="4" fill="{PANEL}"/>'
        f'<path transform="translate(10 7.5) scale(.625)" fill="{COLOURS["l"]}" d="{LOGOS[logo]}"/>'
        f'{lettering(label, LABEL_X, 20.5, LABEL_SIZE)}</svg>\n'
    )


def write(folder):
    """Write every drawing under `folder` and return the files written."""
    drawings = {"header.svg": header()}
    drawings |= {f"projects/{name}.svg": icon(art) for name, art in PROJECTS.items()}
    drawings |= {f"tools/{logo}.svg": plate(logo, label) for logo, label in TOOLS}
    for name, svg in drawings.items():
        file = folder / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(svg, encoding="utf-8")
    return [folder / name for name in drawings]


if __name__ == "__main__":
    print(f"wrote {len(write(ROOT / 'assets'))} drawings to {ROOT / 'assets'}")

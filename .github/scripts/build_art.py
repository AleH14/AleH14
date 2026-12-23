"""Draw the still art of the profile: the header, the section titles, the project icons and the tool plates.

Usage: python build_art.py        (writes everything into assets/)
The facts at the bottom of the profile are drawn by build_stats.py.
The paths in logos.json come from Simple Icons, which are in the public domain (CC0).
"""
import json
import math
import pathlib

from terminal import (
    ADVANCE, BAR, COLOURS, PANEL, PHONE, STILL_CSS, WIDE,
    console, curtain, floor, lettering, person, prompt, sitter, sprite, stride, walker, window, word_cells,
)

ROOT = pathlib.Path(__file__).resolve().parents[2]
LOGOS = json.loads((pathlib.Path(__file__).parent / "logos.json").read_text(encoding="utf-8"))

# --- Header -----------------------------------------------------------------------------------

NAME, ROLE, PLACE = ("ALEJANDRO", "HERNÁNDEZ"), "Computer Science Engineer", "El Salvador"
COMMANDS = (                    # things my projects do, typed one after another
    "count calories from a photo",
    "test what AI really sees",
    "lend books from a school library",
    "order medicine from your phone",
)
TINTS = (COLOURS["w"], "#E4EAFF", COLOURS["w"], COLOURS["w"], "#D2DBFD")

ENTERED = 1.1                   # seconds until "whoami" is typed and entered
STEP = 0.36                     # seconds per pair of steps while building
REACH = 12                      # the hammer lands this far ahead of the feet

HEADER_CSS = """
.entering{transform:translateX(%(typed).1fpx);animation:enter .4s steps(6) .5s backwards}@keyframes enter{from{transform:none}}
.entering .cursor{visibility:hidden;animation:shown %(entered)ss}
.entered{animation:hidden %(entered)ss}.later{animation:hidden %(later).2fs}
.plan{fill:#fff;fill-opacity:.1}
.laid{animation:lay .45s cubic-bezier(.3,1.6,.5,1) backwards}@keyframes lay{from{opacity:0;transform:translateY(-8px)}}
.walk{visibility:hidden;animation:cross linear backwards,shown linear}.rest{animation:hidden linear}
@keyframes cross{from{transform:translateX(%(start)dpx)}to{transform:translateX(%(rest)dpx)}}
.arm{transform-origin:4px -17px;animation:swing %(step)ss ease-in-out infinite}
@keyframes swing{0%%,100%%{transform:rotate(-20deg)}50%%{transform:rotate(55deg)}}
.left,.right,.bob,.arm{animation-iteration-count:%(steps)d}
.raised{transform-origin:10px -17px;animation:hello .45s ease-in-out %(later).2fs 6 alternate}@keyframes hello{to{transform:rotate(24deg)}}
.steam{opacity:.8;animation:steam 1.8s linear 8 backwards;animation-delay:calc(%(later).2fs + var(--puff)*.5s)}
@keyframes steam{from{opacity:0;transform:translateY(3px)}40%%{opacity:.9}to{opacity:0;transform:translateY(-4px)}}
"""


def header(screen):
    wide = screen == WIDE
    names = (" ".join(NAME),) if wide else NAME
    about = (f"{ROLE} from {PLACE}",) if wide else (ROLE, f"from {PLACE}")
    walk = 4.8 if wide else 4.2             # seconds from one side to the other
    size, pitch, column = screen.size, screen.pitch, screen.size * ADVANCE

    built = screen.left + pitch * (1 + max(col for name in names for col, _ in word_cells(name)))
    start, rest = screen.left - 20, built + 17
    y = round(BAR + 2.15 * size)
    command = screen.left + 2 * column
    lines = [prompt(screen.left, y, size), lettering("whoami", command, y, size), curtain("whoami", command, y, size, "entering")]
    plans, wall, crew = [], [], []

    top = y + round(1.2 * size)
    for i, name in enumerate(names):
        sets_off = ENTERED + 0.1 + 0.5 * (len(names) - 1 - i)
        for col, row in word_cells(name):
            x = screen.left + col * pitch
            place = f'x="{x}" y="{top + row * pitch}" width="{pitch - 1}" height="{pitch - 1}" rx="1"'
            lands = sets_off + walk * (x + pitch / 2 - REACH - start) / (rest - start) + 0.04 * (6 - row)
            plans.append(f'<rect class="plan" {place}/>')
            wall.append(f'<rect class="laid" {place} fill="{TINTS[(col * 7 + row * row * 3) % len(TINTS)]}" style="animation-delay:{lands:.2f}s"/>')
        ground, done = top + 7 * pitch + 7, sets_off + walk
        plans.append(floor(ground, screen.width))
        crew.append(
            f'<g transform="translate(0 {ground})">'
            f'<g class="walk" style="animation-delay:{sets_off:.1f}s,{ENTERED}s;animation-duration:{walk}s,{done - ENTERED:.1f}s">{walker()}</g>'
            f'<g class="rest" style="animation-duration:{done:.1f}s"><g transform="translate({rest} 0)">'
            f'{person() if i == len(names) - 1 else sitter()}</g></g></g>'
        )
        top = ground + 19
    y = round(ground + 1.9 * size)
    for i, line in enumerate(about):
        y += round(1.55 * size) if i else 0
        plans.append(lettering(line, screen.left, y, size))
    y += round(2.3 * size)
    later = ENTERED + 0.1 + 0.5 * (len(names) - 1) + walk + 0.3
    commands, typing_css = console(COMMANDS, command, y, size, round(later, 2))
    css = HEADER_CSS % {
        "typed": 6 * column, "entered": ENTERED, "later": later, "start": start, "rest": rest,
        "step": STEP, "steps": math.ceil(later / STEP),
    }
    return window(
        screen.width, y + round(1.5 * size), "alejandro@github",
        f"Alejandro Hernández, {ROLE} from {PLACE}. My projects can {', '.join(COMMANDS[:-1])} and {COMMANDS[-1]}.",
        "".join(lines) + f'<g class="entered">{"".join(plans)}</g>' + "".join(wall) + "".join(crew)
        + f'<g class="later">{prompt(screen.left, y, size)}{commands}</g>',
        css + stride(STEP) + typing_css,
    )


# --- Section titles ---------------------------------------------------------------------------

SECTIONS = ("projects", "tools", "stats")


def chip(word):
    """A section title that looks like a command."""
    column = 19 * ADVANCE
    width = math.ceil(28 + (2 + len(word)) * column)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="36" viewBox="0 0 {width} 36">'
        f'<rect width="{width}" height="36" rx="6" fill="{PANEL}"/>'
        f'{prompt(14, 24.5, 19)}{lettering(word, 14 + 2 * column, 24.5, 19)}</svg>\n'
    )


# --- Project icons ----------------------------------------------------------------------------

PROJECTS = {        # in the order of the README, because the icons take turns to move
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
    "shield": (
        "................",
        ".......ww.......",
        ".....wwddww.....",
        "..wwwddddddwww..",
        "..wddddddddddw..",
        "..wdddddddyydw..",
        "..wddddddyyddw..",
        "..wdyyddyydddw..",
        "..wddyyyyddddw..",
        "...wddyyddddw...",
        "...wddddddddw...",
        "....wddddddw....",
        ".....wddddw.....",
        "......wddw......",
        ".......ww.......",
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
}

# The pixels of each icon that move, and how many columns and rows they shift. None makes them blink.
MOVES = {
    "nutrivision": [        # the camera frame focuses on the apple
        (lambda row, col, ch: ch == "w" and row < 8 and col < 8, (1, 1)),
        (lambda row, col, ch: ch == "w" and row < 8 and col > 7, (-1, 1)),
        (lambda row, col, ch: ch == "w" and row > 7 and col < 8, (1, -1)),
        (lambda row, col, ch: ch == "w" and row > 7 and col > 7, (-1, -1)),
    ],
    "galaxy": [(lambda row, col, ch: ch == "d" or ch == "w" and row in (1, 14), None)],     # stars twinkle
    "library": [(lambda row, col, ch: 5 <= row <= 12 and col in (7, 8), (0, -2))],           # someone takes a book
    "medicine": [(lambda row, col, ch: ch in "oe", (1, -1))],                                # the capsule opens
    "shield": [(lambda row, col, ch: ch == "y", None)],                                      # the check mark glints
    "toolkit": [(lambda row, col, ch: row < 8, (0, -1))],                                    # the lid lifts
}
TURN = 2                # seconds each icon has before the next one moves
ICON_CSS = f"""
.shift{{animation:shift {TURN * len(PROJECTS)}s ease-in-out infinite}}
@keyframes shift{{0%,11%,to{{transform:none}}3%,8%{{transform:translate(var(--x),var(--y))}}}}
.blink{{animation:blink {TURN * len(PROJECTS)}s ease-in-out infinite}}
@keyframes blink{{0%,5.5%,11%,to{{opacity:1}}2.5%,8%{{opacity:.15}}}}
{STILL_CSS}"""


def pieces(name):
    """Split an icon into the part that stays still and the parts that move."""
    art, moves = PROJECTS[name], MOVES[name]

    def owner(row, col):
        ch = art[row][col]
        return next((i for i, (chosen, _) in enumerate(moves) if ch != "." and chosen(row, col, ch)), None)

    def layer(wanted):
        return tuple("".join(ch if owner(row, col) == wanted else "." for col, ch in enumerate(line)) for row, line in enumerate(art))

    return layer(None), [(layer(i), shift) for i, (_, shift) in enumerate(moves)]


def icon(name):
    still, moving = pieces(name)
    delay = f"animation-delay:{1 + TURN * list(PROJECTS).index(name)}s"
    parts = "".join(
        (f'<g class="shift" style="--x:{4 * shift[0]}px;--y:{4 * shift[1]}px;{delay}">' if shift else f'<g class="blink" style="{delay}">')
        + sprite(art, px=4, x=4, y=4) + "</g>"
        for art, shift in moving
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="72" height="72" viewBox="0 0 72 72"><style>{ICON_CSS}</style>'
        f'<rect width="72" height="72" rx="6" fill="{PANEL}"/>'
        f'<g shape-rendering="crispEdges">{sprite(still, px=4, x=4, y=4)}{parts}</g></svg>\n'
    )


# --- Tool plates ------------------------------------------------------------------------------

LABEL_X, LABEL_SIZE = 33, 14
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
    width = math.ceil(LABEL_X + len(label) * LABEL_SIZE * ADVANCE + 11)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="30" viewBox="0 0 {width} 30">'
        f'<rect width="{width}" height="30" rx="4" fill="{PANEL}"/>'
        f'<path transform="translate(10 7.5) scale(.625)" fill="{COLOURS["l"]}" d="{LOGOS[logo]}"/>'
        f'{lettering(label, LABEL_X, 20, LABEL_SIZE)}</svg>\n'
    )


def write(folder):
    """Write every drawing under `folder` and return the files written."""
    drawings = {"header.svg": header(WIDE), "header-phone.svg": header(PHONE)}
    drawings |= {f"sections/{word}.svg": chip(word) for word in SECTIONS}
    drawings |= {f"projects/{name}.svg": icon(name) for name in PROJECTS}
    drawings |= {f"tools/{logo}.svg": plate(logo, label) for logo, label in TOOLS}
    for name, svg in drawings.items():
        file = folder / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(svg, encoding="utf-8")
    return [folder / name for name in drawings]


if __name__ == "__main__":
    print(f"wrote {len(write(ROOT / 'assets'))} drawings to {ROOT / 'assets'}")

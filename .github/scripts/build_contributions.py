"""Draw the GitHub contribution calendar as a wall that the builder puts up block by block.

Usage: GITHUB_TOKEN=... python build_contributions.py <login> <output.svg>
Uses only the standard library.
"""
import datetime
import json
import os
import sys
import urllib.request

from blueprint import (
    BUILDER_CSS, CELL, DAYS, LEFT, PANEL, PITCH, REST, RIGHT, START, WIDTH,
    block, floor, lettering, lettering_width, reached, walker, waver,
)

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionLevel } }
      }
    }
  }
}
"""

LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
RAMP = ("#5B76CC", "#8AA0E8", "#BAC8F9", "#F5F7FF")     # from a little to a lot
EMPTY = 'fill="#fff" fill-opacity=".08"'

SHEET, TOP = 240, 42                # height of the drawing and first row of the wall
GROUND = TOP + DAYS * PITCH + 40

# One loop, in seconds: walk and build, leave the finished wall up, clear it, start again.
LOOP, SETS_OFF, WALK, CLEARS = 26, 1, 9, 24.6
DONE = SETS_OFF + WALK


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "contribution-builder"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    if "errors" in data:
        raise SystemExit(f"GitHub API error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def at(seconds):
    """A moment of the loop as a keyframe percentage."""
    return f"{100 * seconds / LOOP:.2f}%"


def months(weeks):
    """The month names above the wall, as (column, name). Skips a month too short for its name."""
    found, current = [], None
    for col, week in enumerate(weeks):
        first = datetime.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != current and col < len(weeks) - 2:
            if current is not None or first.day <= 7:
                found.append((col, first.strftime("%b")))
            current = first.month
    return found


def key(y):
    """The colour key, ending flush with the right edge of the wall."""
    left = RIGHT - lettering_width("more", 13) - 9 - (5 * PITCH - (PITCH - CELL))
    fills = [EMPTY] + [f'fill="{colour}"' for colour in RAMP]
    blocks = "".join(
        f'<rect x="{left + i * PITCH:.1f}" y="{y - 10}" width="{CELL}" height="{CELL}" rx="2" {fill}/>'
        for i, fill in enumerate(fills)
    )
    return lettering("less", left - 9, y, 13, "m", "end") + blocks + lettering("more", RIGHT, y, 13, "m", "end")


def css(columns):
    swings = "".join(f"{at(DONE + 0.3 + 0.45 * i)}{{transform:rotate({24 * (i % 2)}deg)}}" for i in range(7))
    drops = "".join(
        f".c{col}{{animation-name:c{col}}}@keyframes c{col}{{0%,{at(lands)}{{opacity:0;transform:translateY(-8px)}}"
        f"{at(lands + 0.4)},{at(CLEARS)}{{opacity:1;transform:none}}{at(CLEARS + 0.8)},to{{opacity:0;transform:none}}}}"
        for col, lands in ((col, SETS_OFF + WALK * reached(col)) for col in range(columns))
    )
    delays = "".join(f".r{i}{{animation-delay:{0.05 * i:.2f}s}}" for i in range(1, DAYS))
    return f"""{BUILDER_CSS}
.laid{{animation:{LOOP}s cubic-bezier(.3,1.6,.5,1) infinite both}}{delays}
{drops}
.walk{{visibility:hidden;animation:walk {LOOP}s linear infinite}}
@keyframes walk{{0%,{at(SETS_OFF)}{{visibility:visible;transform:translateX({START}px)}}
{at(DONE)}{{visibility:visible;transform:translateX({REST}px)}}{at(DONE + 0.01)},to{{visibility:hidden;transform:translateX({REST}px)}}}}
.rest{{animation:rest {LOOP}s linear infinite}}
@keyframes rest{{0%,{at(DONE)}{{visibility:hidden}}{at(DONE + 0.01)},to{{visibility:visible}}}}
.hello{{transform-origin:10px -17px;animation:hello {LOOP}s ease-in-out infinite}}
@keyframes hello{{{swings}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
"""


def build(calendar):
    weeks, total = calendar["weeks"], f'{calendar["totalContributions"]:,} contributions'
    wall = []
    for col, week in enumerate(weeks):
        for day in week["contributionDays"]:
            row, level = day["weekday"], LEVELS.get(day["contributionLevel"], 0)
            wall.append(block(col, row, TOP, f'class="day" {EMPTY}'))
            if level:
                wall.append(block(col, row, TOP, f'class="laid c{col} r{DAYS - 1 - row}" fill="{RAMP[level - 1]}"'))
    names = "".join(lettering(name, LEFT + col * PITCH, TOP - 11, 13, "m") for col, name in months(weeks))
    weekdays = "".join(
        lettering(name, LEFT - 10, TOP + row * PITCH + 10, 13, "m", "end") for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri"))
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{SHEET}" viewBox="0 0 {WIDTH} {SHEET}" role="img" aria-labelledby="t d">
<title id="t">{total} in the last year</title>
<desc id="d">A pixel-art builder walks along my GitHub contribution calendar and lays one block for every active day.</desc>
<style>{css(len(weeks))}</style>
<rect width="{WIDTH}" height="{SHEET}" rx="6" fill="{PANEL}"/>
{names}{weekdays}
{"".join(wall)}
{floor(GROUND, "m", 2)}
<g transform="translate(0 {GROUND})"><g class="walk">{walker()}</g><g class="rest"><g transform="translate({REST} 0)">{waver()}</g></g></g>
{lettering(f"{total} built in the last year", LEFT, GROUND + 37, 22)}
{key(GROUND + 36)}
</svg>
'''


def main():
    login, out = sys.argv[1], sys.argv[2]
    token = os.environ["GITHUB_TOKEN"]
    svg = build(fetch(login, token))
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(svg)
    print(f"wrote {out} ({len(svg):,} bytes)")


if __name__ == "__main__":
    main()

"""Render the GitHub contribution calendar as an animated SVG of a worker building it.

Usage: GITHUB_TOKEN=... python build_contributions.py <login> <output.svg>
Uses only the standard library.
"""
import datetime
import json
import os
import sys
import urllib.request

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

CELL, GAP = 11, 3
PITCH = CELL + GAP
LEFT, TOP = 34, 30          # grid origin (room for weekday and month labels)
DURATION = 16               # seconds per loop
WALK_START, WALK_END = 6.0, 80.0   # % of the loop the worker spends crossing the grid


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


def column_start(col, cols):
    """Percent of the loop at which the worker reaches column `col`."""
    span = WALK_END - WALK_START
    return WALK_START + span * (col + 0.5) / cols


def worker():
    """A small pixel-art builder, 2px per pixel, facing right. Origin = feet centre."""
    px = lambda x, y, w, h, cls: f'<rect x="{x*2}" y="{y*2}" width="{w*2}" height="{h*2}" class="{cls}"/>'
    body = "".join([
        px(-3, -17, 7, 2, "w-hat"), px(-4, -15, 9, 1, "w-hat"),           # hard hat with brim
        px(-3, -14, 6, 4, "w-skin"), px(1, -13, 1, 1, "w-ink"),           # face and eye
        px(-3, -10, 6, 5, "w-vest"), px(-3, -8, 6, 1, "w-stripe"),         # safety vest
    ])
    legs_a = px(-3, -5, 2, 5, "w-pants") + px(1, -5, 2, 4, "w-pants") + px(1, -1, 2, 1, "w-ink")
    legs_b = px(-3, -5, 2, 4, "w-pants") + px(1, -5, 2, 5, "w-pants") + px(-3, -1, 2, 1, "w-ink")
    arm = (
        f'<g class="w-arm">'
        + px(2, -9, 3, 1, "w-vest")           # sleeve, held forward
        + px(5, -9, 1, 1, "w-skin")           # hand
        + px(5, -13, 1, 4, "w-handle")        # hammer handle
        + px(4, -15, 3, 2, "w-head")          # hammer head
        + "</g>"
    )
    brick = px(-6, -9, 3, 2, "w-brick")       # brick tucked under the back arm
    return (
        '<g class="w-bob">'
        + f'<g class="legs-a">{legs_a}</g><g class="legs-b">{legs_b}</g>'
        + brick + body + arm
        + "</g>"
    )


def build(cal):
    weeks = cal["weeks"]
    cols = len(weeks)
    width = LEFT + cols * PITCH + 20
    ground = TOP + 7 * PITCH + 34
    height = ground + 30

    css_cols, cells, months = [], [], []
    last_month = None
    for c, week in enumerate(weeks):
        start = column_start(c, cols)
        css_cols.append(
            f"@keyframes k{c}{{0%,{start:.2f}%{{opacity:0;transform:translateY(-8px)}}"
            f"{start + 1.4:.2f}%,93%{{opacity:1;transform:none}}98%,100%{{opacity:0;transform:none}}}}"
            f".k{c}{{animation-name:k{c}}}"
        )
        first = datetime.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last_month and c < cols - 2:
            if last_month is not None or first.day <= 7:
                months.append(f'<text class="lbl" x="{LEFT + c * PITCH}" y="{TOP - 9}">{first.strftime("%b")}</text>')
            last_month = first.month
        for day in week["contributionDays"]:
            r = day["weekday"]
            level = LEVELS.get(day["contributionLevel"], 0)
            x, y = LEFT + c * PITCH, TOP + r * PITCH
            # every cell has a faint blueprint; built cells stack from the bottom row up
            cells.append(f'<rect class="plan" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2"/>')
            if level:
                cells.append(f'<rect class="blk L{level} k{c} r{6 - r}" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2"/>')

    days = "".join(
        f'<text class="lbl" x="{LEFT - 8}" y="{TOP + r * PITCH + 9}" text-anchor="end">{name}</text>'
        for r, name in ((1, "Mon"), (3, "Wed"), (5, "Fri"))
    )
    total = cal["totalContributions"]
    x0 = LEFT - 14
    x1 = LEFT + (cols - 1) * PITCH + CELL / 2

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="t d">
<title id="t">{total} contributions in the last year</title>
<desc id="d">A small construction worker walks across my GitHub contribution calendar, building each week's contributions brick by brick.</desc>
<style>
:root{{--bg:#ffffff;--ink:#1f2328;--mute:#656d76;--plan:#ebedf0;--ground:#d0d7de;
--l1:#9be9a8;--l2:#40c463;--l3:#30a14e;--l4:#216e39;
--hat:#f2b705;--skin:#e0a77a;--vest:#f26b1d;--stripe:#fff3c4;--pants:#2f4a7a;--handle:#8a5a2b;--head:#57606a;--brick:#40c463}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0d1117;--ink:#e6edf3;--mute:#7d8590;--plan:#161b22;--ground:#30363d;
--l1:#0e4429;--l2:#006d32;--l3:#26a641;--l4:#39d353;--stripe:#ffe9a8;--head:#8b949e;--brick:#26a641}}}}
.bg{{fill:var(--bg)}}
.lbl{{fill:var(--mute);font:11px system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}}
.total{{fill:var(--ink);font:600 13px system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}}
.plan{{fill:var(--plan)}}
.ground{{stroke:var(--ground);stroke-width:2;stroke-dasharray:6 5}}
.L1{{fill:var(--l1)}}.L2{{fill:var(--l2)}}.L3{{fill:var(--l3)}}.L4{{fill:var(--l4)}}
.blk{{animation-duration:{DURATION}s;animation-iteration-count:infinite;animation-fill-mode:both;animation-timing-function:cubic-bezier(.3,1.6,.5,1);transform-box:fill-box}}
.r1{{animation-delay:.05s}}.r2{{animation-delay:.1s}}.r3{{animation-delay:.15s}}.r4{{animation-delay:.2s}}.r5{{animation-delay:.25s}}.r6{{animation-delay:.3s}}
{"".join(css_cols)}
.w-hat{{fill:var(--hat)}}.w-skin{{fill:var(--skin)}}.w-vest{{fill:var(--vest)}}.w-stripe{{fill:var(--stripe)}}
.w-pants{{fill:var(--pants)}}.w-ink{{fill:#24292f}}.w-handle{{fill:var(--handle)}}.w-head{{fill:var(--head)}}.w-brick{{fill:var(--brick)}}
.walker{{animation:walk {DURATION}s linear infinite both}}
@keyframes walk{{0%{{transform:translate({x0}px,{ground}px);opacity:0}}3%{{opacity:1}}
{WALK_START}%{{transform:translate({x0}px,{ground}px)}}{WALK_END}%{{transform:translate({x1:.1f}px,{ground}px)}}
93%{{transform:translate({x1:.1f}px,{ground}px);opacity:1}}98%,100%{{transform:translate({x1:.1f}px,{ground}px);opacity:0}}}}
.legs-a{{animation:legA .36s steps(1) infinite}}.legs-b{{animation:legB .36s steps(1) infinite}}
@keyframes legA{{0%{{opacity:1}}50%{{opacity:0}}}}@keyframes legB{{0%{{opacity:0}}50%{{opacity:1}}}}
.w-bob{{animation:bob .36s steps(1) infinite}}@keyframes bob{{0%{{transform:none}}50%{{transform:translateY(-2px)}}}}
.w-arm{{transform-origin:4px -17px;animation:hammer .36s ease-in-out infinite}}
@keyframes hammer{{0%,100%{{transform:rotate(-20deg)}}50%{{transform:rotate(55deg)}}}}
.done{{animation:done {DURATION}s ease-out infinite both}}
@keyframes done{{0%,81%{{opacity:0;transform:translateY(4px)}}85%,93%{{opacity:1;transform:none}}98%,100%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{
.blk,.walker,.legs-a,.legs-b,.w-bob,.w-arm,.done{{animation:none}}
.legs-b{{opacity:0}}
.walker{{transform:translate({x1:.1f}px,{ground}px)}}
}}
</style>
<rect class="bg" width="100%" height="100%" rx="10"/>
{"".join(months)}{days}
{"".join(cells)}
<line class="ground" x1="{LEFT - 20}" y1="{ground + 1}" x2="{width - 14}" y2="{ground + 1}"/>
<g class="walker">{worker()}</g>
<text class="total done" x="{LEFT}" y="{ground - 12}">{total:,} contributions built in the last year</text>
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

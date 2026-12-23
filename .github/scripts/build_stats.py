"""Draw a few facts about my work on GitHub as a terminal window. Every builder is a person, every block a real thing.

Usage: GITHUB_TOKEN=... python build_stats.py <login> <output folder>
Uses only the standard library and public data.
"""
import json
import os
import pathlib
import re
import sys
import textwrap
import unicodedata
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from typing import NamedTuple

from terminal import ADVANCE, BAR, COLOURS, OUTFITS, PHONE, WIDE, floor, lettering, person, stride, walker, window

QUERY = """
query($login: String!, $proposed: String!, $merged: String!) {
  user(login: $login) {
    name
    contributionsCollection { contributionYears }
    repositories(first: 100, privacy: PUBLIC, isFork: false, ownerAffiliations: OWNER) { nodes { name } }
  }
  proposed: search(query: $proposed, type: ISSUE) { issueCount }
  merged: search(query: $merged, type: ISSUE) { issueCount }
}
"""
YEAR = """y{0}: contributionsCollection(from: "{0}-01-01T00:00:00Z", to: "{0}-12-31T23:59:59Z") {{
  contributionCalendar {{ weeks {{ contributionDays {{ date contributionCount }} }} }}
}}"""


HOME = "America/El_Salvador"    # a day ends at my midnight. The workflow's own clock would cut evenings off and break streaks.


class Facts(NamedTuple):
    people: int         # who have built projects with me
    shared: int         # projects of mine that others worked on too
    projects: int       # public projects of mine
    merged: int         # pull requests that were merged
    proposed: int       # pull requests I opened
    run: int            # most days in a row with a contribution


class Fact(NamedTuple):
    text: str
    lit: int            # blocks that count
    total: int          # blocks in the row


# --- Counting ---------------------------------------------------------------------------------

def calendar(years):
    """Every day of every year GitHub answered, as (date, contributions), oldest first."""
    return sorted(
        (day["date"], day["contributionCount"])
        for year in years.values() for week in year["contributionCalendar"]["weeks"] for day in week["contributionDays"]
    )


def longest_run(days):
    """The most days in a row with a contribution. `days` are (date, count), oldest first."""
    best = run = 0
    for _, count in days:
        run = run + 1 if count else 0
        best = max(best, run)
    return best


def plain(name):
    """A name without accents or capitals, to compare it with another."""
    return "".join(ch for ch in unicodedata.normalize("NFKD", name or "") if not unicodedata.combining(ch)).casefold().strip()


def teammates(projects, login, names):
    """The people who worked on `projects` besides me, and how many projects they were in.
    Bots don't count, and neither does another account with my own name."""
    me = plain(names.get(login))
    others = {
        project: {who for who, kind in crew if kind == "User" and who != login and not (me and plain(names.get(who)) == me)}
        for project, crew in projects.items()
    }
    return set().union(*others.values()), sum(bool(crew) for crew in others.values())


# --- Asking GitHub ----------------------------------------------------------------------------

def ask(path, token, body=None):
    """The JSON that GitHub's API answers, or None for an empty answer."""
    request = urllib.request.Request(
        f"https://api.github.com/{path}",
        data=json.dumps(body).encode() if body else None,
        headers={
            "Authorization": f"bearer {token}", "Accept": "application/vnd.github+json",
            "Time-Zone": HOME, "User-Agent": "profile-stats",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read() or "null")


def query(text, token, **variables):
    answer = ask("graphql", token, {"query": text, "variables": variables})
    if "errors" in answer:
        raise SystemExit(f"GitHub API error: {answer['errors']}")
    return answer["data"]


def fetch(login, token):
    pulls = f"author:{login} is:pr is:public"
    data = query(QUERY, token, login=login, proposed=pulls, merged=f"{pulls} is:merged")
    user = data["user"]
    years = "".join(YEAR.format(year) for year in user["contributionsCollection"]["contributionYears"])
    days = calendar(query(f"query($login: String!) {{ user(login: $login) {{ {years} }} }}", token, login=login)["user"])
    repos = [node["name"] for node in user["repositories"]["nodes"] if node["name"] != login]      # the profile itself is not a project

    with ThreadPoolExecutor(8) as pool:
        crews = pool.map(lambda repo: ask(f"repos/{login}/{repo}/contributors?per_page=100", token) or [], repos)
        projects = {repo: [(member["login"], member["type"]) for member in crew] for repo, crew in zip(repos, crews)}
        logins = sorted({who for crew in projects.values() for who, kind in crew if kind == "User"})
        names = dict(zip(logins, pool.map(lambda who: ask(f"users/{who}", token)["name"], logins)))
    names[login] = user["name"]

    people, shared = teammates(projects, login, names)
    return Facts(len(people), shared, len(projects), data["merged"]["issueCount"], data["proposed"]["issueCount"], longest_run(days))


# --- Drawing ----------------------------------------------------------------------------------

def sentences(facts):
    """The facts worth telling. The first one, about people, is drawn with builders instead of blocks."""
    told = []
    if facts.people:
        who = "1 person has" if facts.people == 1 else f"{facts.people} people have"
        told.append(Fact(f"{who} built projects with me", 0, 0))
    if facts.shared:
        told.append(Fact(f"I built {facts.shared} of my {facts.projects} projects with a team", facts.shared, facts.projects))
    if facts.merged:
        was = "was" if facts.merged == 1 else "were"
        told.append(Fact(f"{facts.merged} of my {facts.proposed} proposed changes {was} merged", facts.merged, facts.proposed))
    if facts.run > 1:
        told.append(Fact(f"{facts.run} days in a row is my longest streak", facts.run, facts.run))
    return told


SPEED, STAY = 70, 9         # my walk in pixels per second, and seconds I stop at the end of the row
PITCH = 12                  # one block plus its gap
GREET = 1.4                 # seconds a teammate keeps an arm up


def css(spot, width):
    """I walk in, stop next to my teammates, wave, and walk out on the other side. Then again."""
    arrives, leaves = (spot + 20) / SPEED, (spot + 20) / SPEED + STAY
    loop = leaves + (width + 20 - spot) / SPEED
    at = lambda seconds: f"{100 * seconds / loop:.2f}%"
    swings = "".join(f"{at(arrives + 0.3 + 0.4 * i)}{{transform:rotate({24 * (i % 2)}deg)}}" for i in range(7))
    timing = {"loop": loop, "arrives": arrives, "leaves": leaves}
    return timing, f"""
.stroll{{visibility:hidden;animation:stroll {loop:.2f}s linear infinite}}
@keyframes stroll{{0%{{visibility:visible;transform:translateX(-20px)}}{at(arrives)}{{visibility:visible;transform:translateX({spot:.0f}px)}}
{at(arrives + .01)},{at(leaves)}{{visibility:hidden;transform:translateX({spot:.0f}px)}}{at(leaves + .01)}{{visibility:visible;transform:translateX({spot:.0f}px)}}to{{visibility:visible;transform:translateX({width + 20}px)}}}}
.me{{animation:me {loop:.2f}s linear infinite}}
@keyframes me{{0%,{at(arrives)}{{visibility:hidden}}{at(arrives + .01)},{at(leaves)}{{visibility:visible}}{at(leaves + .01)},to{{visibility:hidden}}}}
.me .raised{{transform-origin:10px -17px;animation:hello {loop:.2f}s ease-in-out infinite}}@keyframes hello{{0%{{transform:none}}{swings}to{{transform:none}}}}
.mate .raised{{opacity:0;animation:raise {loop:.2f}s steps(1) var(--greets) infinite}}@keyframes raise{{0%{{opacity:1}}{at(GREET)}{{opacity:0}}}}
.mate .lowered{{animation:lower {loop:.2f}s steps(1) var(--greets) infinite}}@keyframes lower{{0%{{opacity:0}}{at(GREET)}{{opacity:1}}}}
.lit{{fill:{COLOURS["w"]};animation:glint {loop:.2f}s infinite}}@keyframes glint{{0%{{fill:{COLOURS["y"]}}}{at(1.2)},to{{fill:{COLOURS["w"]}}}}}
.unlit{{fill:#fff;fill-opacity:.16}}
{stride(0.5)}"""


def passes(x, spot, timing):
    """The second I walk past `x`."""
    return (x + 20) / SPEED if x <= spot else timing["leaves"] + (x - spot) / SPEED


def stats(facts, screen):
    size, column, room = screen.size - 1, (screen.size - 1) * ADVANCE, screen.width - 2 * screen.left
    apart = min(38, (room - 46) / max(facts.people, 1))
    spot = screen.left + 13 + facts.people * apart + 8
    timing, moves = css(spot, screen.width)
    told, body, y = sentences(facts), [], BAR + round(2.15 * size)

    for fact in told:
        for i, line in enumerate(textwrap.wrap(fact.text, int(room / column))):
            y += round(1.4 * size) if i else 0
            for part in re.finditer(r"\d+|\D+", line):          # numbers in yellow, the way an editor would
                if part[0].strip():
                    body.append(lettering(part[0], screen.left + part.start() * column, y, size, "y" if part[0].isdigit() else "w"))
        if fact.total:
            y += 15
            for i in range(fact.total):
                row, col = divmod(i, room // PITCH)
                x = screen.left + col * PITCH
                look = f'class="lit" style="animation-delay:{passes(x, spot, timing):.2f}s"' if i < fact.lit else 'class="unlit"'
                body.append(f'<rect {look} x="{x}" y="{y + row * PITCH}" width="{PITCH - 3}" height="{PITCH - 3}" rx="2"/>')
            y += row * PITCH + PITCH - 3
        else:
            y += 58
            body.append(floor(y, screen.width))
            for i in range(facts.people):
                x = screen.left + 13 + i * apart
                body.append(
                    f'<g class="mate" style="--greets:{passes(x, spot, timing) - .5:.2f}s" transform="translate({x:.1f} {y})">'
                    f'{person(OUTFITS[i % len(OUTFITS)], ("raised", "lowered"))}</g>'
                )
            body.append(
                f'<g transform="translate(0 {y})"><g class="stroll">{walker()}</g>'
                f'<g class="me"><g transform="translate({spot:.1f} 0)">{person()}</g></g></g>'
            )
        y += round(2.25 * size)
    return window(
        screen.width, y - round(size * .8), "updated twice a day",
        "My work on GitHub in numbers. " + " ".join(f"{fact.text}." for fact in told), "".join(body), moves,
    )


def write(facts, folder):
    """Write the drawings into `folder` and return the files written."""
    folder.mkdir(parents=True, exist_ok=True)
    drawings = {folder / "stats.svg": stats(facts, WIDE), folder / "stats-phone.svg": stats(facts, PHONE)}
    for file, svg in drawings.items():
        file.write_text(svg, encoding="utf-8")
    return list(drawings)


if __name__ == "__main__":
    found = fetch(sys.argv[1], os.environ["GITHUB_TOKEN"])
    write(found, pathlib.Path(sys.argv[2]))
    print(found)

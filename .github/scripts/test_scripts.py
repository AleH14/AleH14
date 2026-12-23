"""Run with: python -m unittest discover .github/scripts"""
import datetime
import pathlib
import tempfile
import unittest
import xml.etree.ElementTree as ET

import blueprint
import build_art
import build_contributions

SVG = "{http://www.w3.org/2000/svg}"


def parse(fragment):
    """Parse an SVG fragment and return its root element."""
    return ET.fromstring(f"<svg>{fragment}</svg>")


class BlockLetters(unittest.TestCase):
    def test_each_name_is_exactly_one_github_year(self):
        for word in ("ALEJANDRO", "HERNÁNDEZ"):
            with self.subTest(word=word):
                cells = blueprint.word_cells(word)
                self.assertEqual(blueprint.WEEKS, max(col for col, _ in cells) + 1)
                self.assertEqual(set(range(blueprint.DAYS)), {row for _, row in cells})

    def test_accent_changes_the_letter(self):
        self.assertNotEqual(blueprint.word_cells("A"), blueprint.word_cells("Á"))

    def test_letter_without_a_drawing_is_named_in_the_error(self):
        with self.assertRaisesRegex(ValueError, "Q"):
            blueprint.word_cells("QA")


class Lettering(unittest.TestCase):
    def ink_edges(self, text, x, anchor):
        group = parse(blueprint.lettering(text, x, 40, 30, anchor=anchor)).find("g")
        start = float(group.get("transform").split("(")[1].split()[0])
        lead = blueprint.glyph(text[0]).left * 30 / blueprint.EM
        return start + lead, start + lead + blueprint.lettering_width(text, 30)

    def test_start_puts_the_ink_on_the_left_edge(self):
        self.assertAlmostEqual(54, self.ink_edges("Computer", 54, "start")[0], places=1)

    def test_end_puts_the_ink_on_the_right_edge(self):
        self.assertAlmostEqual(793, self.ink_edges("El Salvador", 793, "end")[1], places=1)

    def test_letter_without_an_outline_is_named_in_the_error(self):
        with self.assertRaisesRegex(ValueError, "漢"):
            blueprint.lettering("漢", 0, 0, 12)


class Sprites(unittest.TestCase):
    def test_neighbouring_pixels_of_one_colour_become_one_rect(self):
        rects = parse(blueprint.sprite(("yy.o",), px=2)).findall("rect")
        self.assertEqual([("0", "4"), ("6", "2")], [(r.get("x"), r.get("width")) for r in rects])

    def test_every_builder_drawing_uses_known_colours(self):
        for name, art in blueprint.BUILDER.items():
            with self.subTest(name=name):
                self.assertLessEqual(set("".join(art)), set(blueprint.COLOURS) | {"."})


class Header(unittest.TestCase):
    def setUp(self):
        self.svg = build_art.header()
        self.root = ET.fromstring(self.svg)

    def blocks(self, kind):
        return sorted(
            (int(r.get("x")), int(r.get("y"))) for r in self.root.iter(f"{SVG}rect") if r.get("class") == kind
        )

    def test_every_planned_block_gets_built(self):
        expected = sum(len(blueprint.word_cells(word)) for word in ("ALEJANDRO", "HERNÁNDEZ"))
        self.assertEqual(expected, len(self.blocks("laid")))
        self.assertEqual(self.blocks("plan"), self.blocks("laid"))

    def test_name_fills_the_same_width_as_the_calendar(self):
        xs = [x for x, _ in self.blocks("laid")]
        self.assertEqual((blueprint.LEFT, blueprint.RIGHT), (min(xs), max(xs) + blueprint.CELL))

    def test_screen_readers_get_name_role_and_place(self):
        spoken = self.root.find(f"{SVG}title").text
        for fact in ("Alejandro Hernández", "Computer Science Engineer", "El Salvador"):
            self.assertIn(fact, spoken)


class ProjectIcons(unittest.TestCase):
    def test_every_icon_is_16_by_16_in_known_colours(self):
        for name, art in build_art.PROJECTS.items():
            with self.subTest(name=name):
                self.assertEqual([16] * 16, [len(line) for line in art])
                self.assertLessEqual(set("".join(art)), set(blueprint.COLOURS) | {"."})


class ToolPlates(unittest.TestCase):
    def test_label_ends_before_the_edge_of_the_plate(self):
        for logo, label in build_art.TOOLS:
            with self.subTest(label=label):
                width = float(ET.fromstring(build_art.plate(logo, label)).get("width"))
                label_end = build_art.LABEL_X + blueprint.lettering_width(label, build_art.LABEL_SIZE)
                self.assertGreaterEqual(width - label_end, 8)


class WrittenFiles(unittest.TestCase):
    def test_every_file_is_valid_and_asks_nothing_from_other_sites(self):
        with tempfile.TemporaryDirectory() as folder:
            files = build_art.write(pathlib.Path(folder))
            self.assertEqual(1 + len(build_art.PROJECTS) + len(build_art.TOOLS), len(files))
            for file in files:
                with self.subTest(file=file.name):
                    svg = file.read_text(encoding="utf-8")
                    ET.fromstring(svg)
                    self.assertNotRegex(svg.replace("http://www.w3.org/2000/svg", ""), r"https?:|@import|<script|<image")


QUIET = "NONE"
LEVELS = (QUIET, "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")


def year(level_of=lambda n: LEVELS[n % 5], weeks=53, last_day=datetime.date(2026, 12, 22)):
    """A calendar in the shape GitHub returns it, ending on `last_day`."""
    sunday = last_day - datetime.timedelta(days=last_day.isoweekday() % 7)
    first = sunday - datetime.timedelta(weeks=weeks - 1)
    days = [first + datetime.timedelta(days=n) for n in range((last_day - first).days + 1)]
    entries = [
        {"date": day.isoformat(), "weekday": day.isoweekday() % 7, "contributionLevel": level_of(n)}
        for n, day in enumerate(days)
    ]
    return {
        "totalContributions": 1234,
        "weeks": [{"contributionDays": entries[i:i + 7]} for i in range(0, len(entries), 7)],
    }


class Calendar(unittest.TestCase):
    def rects(self, calendar, kind):
        root = ET.fromstring(build_contributions.build(calendar))
        return [r for r in root.iter(f"{SVG}rect") if kind in (r.get("class") or "").split()]

    def test_one_block_is_laid_per_active_day(self):
        calendar = year()
        active = sum(day["contributionLevel"] != QUIET for week in calendar["weeks"] for day in week["contributionDays"])
        self.assertEqual(active, len(self.rects(calendar, "laid")))

    def test_each_level_has_its_own_colour(self):
        fills = [self.rects(year(lambda n: level), "laid")[0].get("fill") for level in LEVELS[1:]]
        self.assertEqual(list(build_contributions.RAMP), fills)

    def test_year_lines_up_with_the_name_in_the_header(self):
        xs = [int(r.get("x")) for r in self.rects(year(lambda n: LEVELS[4]), "laid")]
        self.assertEqual((blueprint.LEFT, blueprint.RIGHT), (min(xs), max(xs) + blueprint.CELL))

    def test_a_54_week_year_stays_on_the_sheet(self):
        xs = [int(r.get("x")) for r in self.rects(year(lambda n: LEVELS[4], weeks=54), "laid")]
        self.assertLessEqual(max(xs) + blueprint.CELL, blueprint.WIDTH - 30)

    def test_a_year_without_contributions_still_draws(self):
        self.assertEqual([], self.rects(year(lambda n: QUIET), "laid"))

    def test_total_is_available_to_screen_readers(self):
        root = ET.fromstring(build_contributions.build(year()))
        self.assertIn("1,234 contributions", root.find(f"{SVG}title").text)

    def test_month_names_never_touch_whatever_the_date(self):
        widest = max(blueprint.lettering_width(datetime.date(2026, m, 1).strftime("%b"), 13) for m in range(1, 13))
        for offset in range(0, 366):
            last_day = datetime.date(2026, 1, 1) + datetime.timedelta(days=offset)
            columns = [col for col, _ in build_contributions.months(year(last_day=last_day)["weeks"])]
            gaps = [(b - a) * blueprint.PITCH for a, b in zip(columns, columns[1:])]
            with self.subTest(last_day=last_day):
                self.assertGreater(min(gaps), widest + 6)


if __name__ == "__main__":
    unittest.main()

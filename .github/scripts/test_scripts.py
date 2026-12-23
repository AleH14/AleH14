"""Run with: python -m unittest discover .github/scripts"""
import datetime
import io
import pathlib
import re
import tempfile
import unittest
import unittest.mock
import xml.etree.ElementTree as ET

import build_art
import build_stats
import terminal
from terminal import PHONE, WIDE

SVG = "{http://www.w3.org/2000/svg}"


def parse(fragment):
    """Parse an SVG fragment and return its root element."""
    return ET.fromstring(f"<svg>{fragment}</svg>")


def rects(root, kind):
    return [r for r in root.iter(f"{SVG}rect") if kind in (r.get("class") or "").split()]


def text_edges(svg):
    """The left and right edge of every piece of text in a drawing."""
    edges = []
    for group in ET.fromstring(svg).iter(f"{SVG}g"):
        found = re.fullmatch(r"translate\((\S+) \S+\) scale\((\S+) \S+\)", group.get("transform") or "")
        if found:
            x, scale = map(float, found.groups())
            last = float(re.search(r"\((\d+)\)", group[-1].get("transform")).group(1))
            edges.append((x, x + (last + terminal.ADVANCE * terminal.EM) * scale))
    return edges


class BlockLetters(unittest.TestCase):
    def test_letters_are_seven_rows_tall(self):
        self.assertEqual(set(range(7)), {row for _, row in terminal.word_cells("ALEJANDRO HERNÁNDEZ")})

    def test_a_space_separates_words_by_more_than_the_gap_between_letters(self):
        first = max(col for col, _ in terminal.word_cells("ALEJANDRO"))
        both = sorted({col for col, _ in terminal.word_cells("ALEJANDRO HERNÁNDEZ")})
        self.assertGreaterEqual(min(col for col in both if col > first) - first, 4)

    def test_accent_changes_the_letter(self):
        self.assertNotEqual(terminal.word_cells("A"), terminal.word_cells("Á"))

    def test_letter_without_a_drawing_is_named_in_the_error(self):
        with self.assertRaisesRegex(ValueError, "Q"):
            terminal.word_cells("QA")


class Lettering(unittest.TestCase):
    def test_every_letter_takes_one_column(self):
        paths = parse(terminal.lettering("a b", 0, 0, 20)).find("g").findall("path")
        self.assertEqual(["translate(0)", f"translate({2 * terminal.ADVANCE * terminal.EM:g})"], [p.get("transform") for p in paths])

    def test_letter_without_an_outline_is_named_in_the_error(self):
        with self.assertRaisesRegex(ValueError, "漢"):
            terminal.lettering("漢", 0, 0, 12)


class Sprites(unittest.TestCase):
    def test_neighbouring_pixels_of_one_colour_become_one_rect(self):
        found = parse(terminal.sprite(("yy.o",), px=2)).findall("rect")
        self.assertEqual([("0", "4"), ("6", "2")], [(r.get("x"), r.get("width")) for r in found])

    def test_every_builder_drawing_uses_known_colours(self):
        for name, art in terminal.BUILDER.items():
            with self.subTest(name=name):
                self.assertLessEqual(set("".join(art)), set(terminal.COLOURS) | {"."})

    def test_nobody_else_wears_the_yellow_hat_and_orange_vest(self):
        self.assertNotIn("yo", [outfit[:2] for outfit in terminal.OUTFITS])


class Typing(unittest.TestCase):
    COMMANDS = ("one", "a longer command")

    def test_commands_follow_each_other_without_a_gap(self):
        first, second = terminal.schedule(self.COMMANDS)
        self.assertEqual(0, first.starts)
        self.assertEqual(first.gone, second.starts)

    def test_a_longer_command_takes_longer_to_type_but_stays_up_as_long(self):
        first, second = terminal.schedule(self.COMMANDS)
        self.assertGreater(second.typed - second.types, first.typed - first.types)
        self.assertAlmostEqual(first.goes - first.typed, second.goes - second.typed)

    def test_without_animation_only_the_first_command_shows(self):
        _, css = terminal.console(self.COMMANDS, 0, 0, 20, begins=1)
        still = re.sub(r"@keyframes [\w-]+\{(?:[^{}]*\{[^{}]*\})*\}", "", css)
        self.assertNotRegex(still, r"\.command-0[^{]*\{[^}]*opacity:0")
        self.assertRegex(still, r"\.command-1[^{]*\{[^}]*opacity:0")


class Header(unittest.TestCase):
    def test_every_planned_block_gets_built(self):
        for screen in (WIDE, PHONE):
            with self.subTest(screen=screen):
                root = ET.fromstring(build_art.header(screen))
                place = lambda kind: sorted((r.get("x"), r.get("y")) for r in rects(root, kind))
                self.assertEqual(len(terminal.word_cells("ALEJANDRO") + terminal.word_cells("HERNÁNDEZ")), len(place("laid")))
                self.assertEqual(place("plan"), place("laid"))

    def test_name_is_one_modest_line_on_desktop(self):
        root = ET.fromstring(build_art.header(WIDE))
        ys = [int(r.get("y")) for r in rects(root, "laid")]
        self.assertLess(max(ys) - min(ys), int(root.get("height")) / 4)

    def test_everything_stays_inside_the_window(self):
        for screen in (WIDE, PHONE):
            svg = build_art.header(screen)
            with self.subTest(screen=screen):
                edges = text_edges(svg)
                self.assertGreater(len(edges), 5)
                self.assertGreaterEqual(min(left for left, _ in edges), 10)
                self.assertLessEqual(max(right for _, right in edges), screen.width - 10)
                self.assertLess(max(int(r.get("x")) for r in rects(ET.fromstring(svg), "laid")), screen.width - 40)

    def test_screen_readers_get_name_role_and_place(self):
        spoken = ET.fromstring(build_art.header(WIDE)).find(f"{SVG}title").text
        for fact in ("Alejandro Hernández", "Computer Science Engineer", "El Salvador"):
            self.assertIn(fact, spoken)


class ProjectIcons(unittest.TestCase):
    def test_every_icon_is_16_by_16_in_known_colours(self):
        for name, art in build_art.PROJECTS.items():
            with self.subTest(name=name):
                self.assertEqual([16] * 16, [len(line) for line in art])
                self.assertLessEqual(set("".join(art)), set(terminal.COLOURS) | {"."})

    def test_every_icon_has_a_part_that_moves_and_a_part_that_does_not(self):
        for name in build_art.PROJECTS:
            with self.subTest(name=name):
                still, moving = build_art.pieces(name)
                self.assertTrue(moving)
                self.assertTrue(set("".join(still)) - {"."})
                together = ["".join(sorted(column)[-1] for column in zip(*lines)) for lines in zip(still, *(p for p, _ in moving))]
                self.assertEqual(list(build_art.PROJECTS[name]), together)

    def test_icons_take_turns(self):
        delays = [re.search(r"animation-delay:([\d.]+)s", build_art.icon(name)).group(1) for name in build_art.PROJECTS]
        self.assertEqual(len(delays), len(set(delays)))


class ToolPlates(unittest.TestCase):
    def test_label_ends_before_the_edge_of_the_plate(self):
        for logo, label in build_art.TOOLS:
            with self.subTest(label=label):
                svg = build_art.plate(logo, label)
                self.assertGreaterEqual(float(ET.fromstring(svg).get("width")) - text_edges(svg)[0][1], 8)


class WrittenFiles(unittest.TestCase):
    def test_every_file_is_valid_and_asks_nothing_from_other_sites(self):
        with tempfile.TemporaryDirectory() as folder:
            files = build_art.write(pathlib.Path(folder)) + build_stats.write(FACTS, pathlib.Path(folder))
            self.assertEqual(4 + len(build_art.SECTIONS) + len(build_art.PROJECTS) + len(build_art.TOOLS), len(set(files)))
            for file in files:
                with self.subTest(file=file.name):
                    svg = file.read_text(encoding="utf-8")
                    ET.fromstring(svg)
                    self.assertNotRegex(svg.replace("http://www.w3.org/2000/svg", ""), r"https?:|@import|<script|<image")


FACTS = build_stats.Facts(people=10, shared=15, projects=26, merged=61, proposed=64, run=21)


class Counting(unittest.TestCase):
    def days(self, *counts):
        first = datetime.date(2026, 1, 1)
        return [((first + datetime.timedelta(days=i)).isoformat(), n) for i, n in enumerate(counts)]

    def test_longest_run_is_the_most_active_days_in_a_row(self):
        self.assertEqual(3, build_stats.longest_run(self.days(1, 0, 2, 5, 1, 0, 1, 1)))

    def test_a_run_goes_on_over_new_year(self):
        answer = {
            "y2025": {"contributionCalendar": {"weeks": [{"contributionDays": [
                {"date": "2025-12-30", "contributionCount": 1}, {"date": "2025-12-31", "contributionCount": 4}]}]}},
            "y2026": {"contributionCalendar": {"weeks": [{"contributionDays": [
                {"date": "2026-01-01", "contributionCount": 2}, {"date": "2026-01-02", "contributionCount": 0}]}]}},
        }
        self.assertEqual(3, build_stats.longest_run(build_stats.calendar(answer)))

    def test_longest_run_without_activity_is_zero(self):
        self.assertEqual(0, build_stats.longest_run(self.days(0, 0)))

    def test_teammates_are_other_people(self):
        projects = {
            "library": [("AleH14", "User"), ("ana", "User"), ("Copilot", "Bot")],
            "app": [("ana", "User"), ("luis", "User")],
            "solo": [("AleH14", "User"), ("my-other-account", "User")],
        }
        names = {"AleH14": "Alejandro Hernández", "my-other-account": "alejandro hernandez", "ana": "Ana", "luis": None}
        self.assertEqual(({"ana", "luis"}, 2), build_stats.teammates(projects, "AleH14", names))


class AskingGitHub(unittest.TestCase):
    def test_days_are_counted_in_my_time_zone(self):
        with unittest.mock.patch("urllib.request.urlopen", return_value=io.BytesIO(b"{}")) as urlopen:
            build_stats.ask("graphql", "token", {"query": ""})
        self.assertEqual("America/El_Salvador", urlopen.call_args[0][0].get_header("Time-zone"))


class Sentences(unittest.TestCase):
    def test_one_is_singular(self):
        facts = FACTS._replace(people=1, shared=1, merged=1)
        said = [fact.text for fact in build_stats.sentences(facts)]
        self.assertEqual("1 person has built projects with me", said[0])
        self.assertIn("1 of my 64 proposed changes was merged", said)

    def test_each_fact_fits_on_one_line_of_a_phone(self):
        columns = int((PHONE.width - 2 * PHONE.left) / ((PHONE.size - 1) * terminal.ADVANCE))
        for fact in build_stats.sentences(FACTS):
            with self.subTest(fact=fact.text):
                self.assertLessEqual(len(fact.text), columns)

    def test_a_fact_with_nothing_to_show_is_left_out(self):
        nothing = build_stats.Facts(0, 0, 0, 0, 0, 0)
        self.assertEqual([], build_stats.sentences(nothing))
        for screen in (WIDE, PHONE):
            ET.fromstring(build_stats.stats(nothing, screen))


class Stats(unittest.TestCase):
    def test_one_builder_per_teammate(self):
        for screen in (WIDE, PHONE):
            crew = [g for g in ET.fromstring(build_stats.stats(FACTS, screen)).iter(f"{SVG}g") if g.get("class") == "mate"]
            self.assertEqual(10, len(crew))

    def test_one_block_per_thing_counted(self):
        for screen in (WIDE, PHONE):
            root = ET.fromstring(build_stats.stats(FACTS, screen))
            self.assertEqual(15 + 61 + 21, len(rects(root, "lit")))
            self.assertEqual((26 - 15) + (64 - 61), len(rects(root, "unlit")))

    def test_everything_stays_inside_the_window_even_with_much_bigger_numbers(self):
        busy = build_stats.Facts(people=45, shared=180, projects=240, merged=1480, proposed=1520, run=366)
        for facts in (FACTS, busy):
            for screen in (WIDE, PHONE):
                with self.subTest(facts=facts, screen=screen):
                    svg = build_stats.stats(facts, screen)
                    root = ET.fromstring(svg)
                    self.assertLessEqual(max(right for _, right in text_edges(svg)), screen.width - 10)
                    blocks = rects(root, "lit") + rects(root, "unlit")
                    self.assertLessEqual(max(int(r.get("x")) for r in blocks), screen.width - 20)
                    self.assertLessEqual(max(int(r.get("y")) for r in blocks), int(root.get("height")) - 20)
                    crew = [g for g in root.iter(f"{SVG}g") if g.get("class") == "mate"]
                    self.assertLessEqual(max(float(re.search(r"\((\S+)", g.get("transform")).group(1)) for g in crew), screen.width - 50)

    def test_every_fact_is_available_to_screen_readers(self):
        spoken = ET.fromstring(build_stats.stats(FACTS, WIDE)).find(f"{SVG}title").text
        for fact in build_stats.sentences(FACTS):
            self.assertIn(fact.text, spoken)


if __name__ == "__main__":
    unittest.main()

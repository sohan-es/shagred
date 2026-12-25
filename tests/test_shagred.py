import contextlib
import io
import json
import re
import tempfile
import unittest
from collections import Counter
from importlib.resources import files
from pathlib import Path

from shagred import demo
from shagred.banglish import COUNTED, GROUPS, NEGATIVES, OTHER_WORDS, STYLES, WAYS, variants
from shagred.cli import main
from shagred.core import Case, ConfigError, Result, gap, judge, likely_range, load, questions, run, scores
from shagred.report import failures, page, verdict

FOOD = str(files("shagred") / "food.toml")


def quiet(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(argv))
    return code, out.getvalue(), err.getvalue()


class Banglish(unittest.TestCase):
    def test_no_word_is_in_two_groups(self):
        for groups in (GROUPS, COUNTED):
            words = Counter(w for g in groups for w in g)
            self.assertEqual([w for w, n in words.items() if n > 1], [])
        self.assertFalse(NEGATIVES & {w for g in GROUPS for w in g})

    def test_common_spellings_come_more_often(self):
        seen = Counter(v for seed in range(400) for v in variants("bhalo", "spelling", 1, str(seed)))
        self.assertGreater(seen["valo"], 5 * seen["vlo"])
        self.assertGreater(seen["vlo"], 0)
        self.assertEqual(set(seen) - set(WAYS["bhalo"]), set())

    def test_same_seed_same_questions(self):
        for style in STYLES:
            a = variants("amar order kothay?", style, 5, "1")
            self.assertEqual(a, variants("amar order kothay?", style, 5, "1"))
            self.assertTrue(a, style)
            self.assertEqual(len(a), len(set(a)))

    def test_numbers_codes_names_and_no_never_change(self):
        line = "Rahim er order AB-4512 ar x77y cancel korben na"
        for style in STYLES:
            for seed in range(150):
                for v in variants(line, style, 4, str(seed), ["Rahim"]):
                    for fixed in ("Rahim", "AB-4512", "x77y"):
                        self.assertIn(fixed, v)
                    self.assertRegex(v, r"\bna\b")

    def test_a_yes_never_becomes_a_no(self):
        line = "nam ta den, naam din, nao, order ta nin, apni jani hoben korun"
        for style in STYLES:
            for seed in range(300):
                for v in variants(line, style, 4, str(seed)):
                    self.assertFalse(NEGATIVES & set(re.findall(r"[a-z']+", v)), v)

    def test_no_stuck_on_a_word_never_changes(self):
        for style in STYLES:
            for seed in range(100):
                for v in variants("order paini, ar lagbena, eta hobena", style, 4, str(seed)):
                    for fixed in ("paini", "lagbena", "hobena"):
                        self.assertIn(fixed, v)

    def test_a_slip_never_makes_another_real_word(self):
        for seed in range(300):
            for style in ("spelling", "short", "typo"):
                for v in variants("amar taka tomar khabar", style, 4, str(seed)):
                    self.assertFalse(OTHER_WORDS & set(v.split()), v)
                    for old, new in zip("amar taka tomar khabar".split(), v.split()):
                        self.assertIs(WAYS.get(new, WAYS[old]), WAYS[old], v)


class Judge(unittest.TestCase):
    case = Case("c", "x", tools=["pay"], args={"amount": 500})

    def test_right_and_wrong(self):
        good = {"name": "pay", "arguments": {"amount": "500", "extra": 1}}
        self.assertEqual(judge(self.case, [good]), "")
        self.assertIn("amount", judge(self.case, [{"name": "pay", "arguments": {"amount": 50}}]))
        self.assertIn("did nothing", judge(self.case, []))
        self.assertIn("cancel", judge(self.case, [good, {"name": "cancel", "arguments": {}}]))
        self.assertIn("amount", judge(self.case, [good, {"name": "pay", "arguments": {"amount": 9}}]))

    def test_two_right_tools_and_a_search_first(self):
        def call(name, **arguments):
            return {"name": name, "arguments": arguments}
        case = Case("c", "x", tools=["dues", "report"], args={"class": 6}, allow=["search"])
        self.assertEqual(judge(case, [call("search", q="x"), call("dues", **{"class": 6})]), "")
        self.assertEqual(judge(case, [call("report", **{"class": "6"})]), "")
        self.assertIn("also use dues or report", judge(case, [call("search")]))
        self.assertIn("class", judge(case, [call("search"), call("dues", **{"class": 7})]))
        self.assertIn("used pay", judge(case, [call("dues", **{"class": 6}), call("pay")]))

    def test_no_tool_wanted(self):
        self.assertEqual(judge(Case("c", "x"), []), "")
        self.assertIn("no tool", judge(Case("c", "x"), [{"name": "pay"}]))


def answers(case, style, marks):
    return [Result(case, style, "q", {}, [], "", {"1": "pass", "0": "fail", "e": "error"}[m]) for m in marks]


class Scores(unittest.TestCase):
    def test_every_case_counts_the_same(self):
        s = scores(answers("a", "typo", "1111111111") + answers("b", "typo", "00"))["typo"]
        self.assertEqual((s["score"], s["right"], s["asked"], s["cases"]), (0.5, 10, 12, 2))

    def test_errors_are_left_out(self):
        s = scores(answers("a", "typo", "1e") + answers("b", "typo", "ee"))["typo"]
        self.assertEqual((s["score"], s["errors"], s["cases"]), (1, 3, 1))

    def test_more_cases_make_the_range_narrower(self):
        self.assertAlmostEqual(likely_range(0.5, 10)[0], 0.2366, 3)  # the known Wilson value
        self.assertAlmostEqual(likely_range(0.5, 10)[1], 0.7634, 3)
        self.assertGreater(likely_range(0.8, 100)[0], likely_range(0.8, 10)[0])
        self.assertEqual(round(likely_range(1, 6)[0], 2), 0.61)

    def test_a_gap_needs_enough_cases(self):
        def worse(n):
            return [r for i in range(n) for r in answers(str(i), "english", "111") + answers(str(i), "typo", "100")]
        self.assertAlmostEqual(gap(worse(4))["chance"], 1 / 16)
        self.assertFalse(gap(worse(4))["real"])
        self.assertIn("could still be luck", verdict(worse(4)))
        self.assertFalse(gap(worse(5))["real"])
        self.assertTrue(gap(worse(6))["real"])
        self.assertTrue(gap(worse(30))["real"])
        same = answers("a", "english", "10") + answers("a", "typo", "10")
        self.assertFalse(gap(same)["real"])
        self.assertIn("did not score lower", verdict(same))
        self.assertIsNone(gap(answers("a", "typo", "1")))

    def test_changed_answers_are_one_failure(self):
        found = failures(answers("a", "typo", "101"))
        self.assertEqual([(g["failed"], g["asked"], g["result"].status) for g in found], [(1, 3, "fail")])


class Whole(unittest.TestCase):
    def test_demo_finds_a_gap_and_saves_files(self):
        with tempfile.TemporaryDirectory() as d:
            code, out, _ = quiet("demo", "--out", d)
            self.assertEqual(code, 0)
            self.assertIn("English", out)
            saved = json.loads((Path(d) / "results.json").read_text())
            self.assertEqual(saved["scores"]["english"]["score"], 1)
            self.assertLess(saved["scores"]["all banglish"]["score"], 1)
            failed = (Path(d) / "failures.jsonl").read_text().splitlines()
            self.assertEqual(len(failed), len({(r["case"], r["question"]) for r in saved["results"] if r["status"] == "fail"}))
            self.assertEqual(quiet("demo", "--out", d, "--min-score", "100")[0], 1)
            self.assertEqual(quiet("demo", "--out", d, "--min-score", "1")[0], 0)

    def test_agent_down_is_an_error_not_a_zero(self):
        _, cases = load(FOOD)
        with demo.server() as url:
            pass
        results = run(url, cases, timeout=3)
        self.assertEqual({r.status for r in results}, {"error"})
        self.assertIsNone(scores(results)["all banglish"]["score"])
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(quiet("run", FOOD, "--url", url, "--out", d)[0], 2)

    def test_every_way_of_typing_is_asked_equally_often(self):
        _, cases = load(FOOD)
        for repeat in (1, 2):
            asked = Counter((c.id, style) for c, style, _ in questions(cases, 4, repeat=repeat))
            self.assertEqual(set(asked.values()), {4 * repeat})
            self.assertEqual(len(asked), len(cases) * 6)

    def test_make_shows_each_line_once_and_counts_must_be_positive(self):
        lines = quiet("make", FOOD)[1].splitlines()
        self.assertEqual(len(lines), len(set(lines)))
        for option in ("--repeat", "--per-style"):
            with self.assertRaises(SystemExit):
                quiet("demo", option, "0")

    def test_init_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "t.toml"
            self.assertEqual(quiet("init", str(f))[0], 0)
            f.write_text("mine")
            self.assertEqual(quiet("init", str(f))[0], 2)
            self.assertEqual(f.read_text(), "mine")

    def test_mistakes_in_the_file_are_explained(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "t.toml"
            for text in ('[[case]]\nid="a"\nbanglish="b"\nexpect={tool=5}', "", "x = ", '[[case]]\nid="a"', '[[case]]\nid="a"\nbanglish="b"',
                         '[[case]]\nid="a"\nbanglish="b"\nexpect={tool="t"}\n' * 2):
                f.write_text(text)
                with self.assertRaises(ConfigError):
                    load(f)
            with self.assertRaises(ConfigError):
                load(Path(d) / "missing.toml")

    def test_report_escapes_what_people_type(self):
        with demo.server() as url:
            html = page(run(url, [Case("c", "<script>x</script> kothay", tools=["t"])]), "<b>")
        self.assertNotIn("<script>", html)
        self.assertNotIn("<b></", html.split("<h1>")[1][:8])


if __name__ == "__main__":
    unittest.main()

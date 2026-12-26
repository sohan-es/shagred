import contextlib
import io
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path
from unittest import mock

from shagred import __version__, demo
from shagred.banglish import COUNTED, GROUPS, NEGATIVES, OTHER_WORDS, STYLES, WAYS, variants
from shagred.cli import main
from shagred.core import TRIED_FIRST, Case, ConfigError, change, gap, judge, likely_range, load, mistake, questions, Result, run, scores
from shagred.models import COMPANIES, Model, Tool, load_app
from shagred.report import failures, page, table, verdict

FOOD = str(files("shagred") / "food.toml")
SERVICES = str(Path(__file__).parent.parent / "questions" / "services.toml")
BENCHMARK = str(Path(SERVICES).with_name("benchmark.toml"))


def quiet(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(argv))
    return code, out.getvalue(), err.getvalue()


class Banglish(unittest.TestCase):
    def test_no_word_is_in_two_groups(self):
        words = Counter(w for g in (*GROUPS, *COUNTED) for w in g)
        self.assertEqual([w for w, n in words.items() if n > 1], ["oder"])  # "their", or "order" in a shop
        self.assertFalse(NEGATIVES & {w for g in GROUPS for w in g})

    def test_common_spellings_come_more_often(self):
        seen = Counter(v for seed in range(400) for v in variants("bhalo", "spelling", 1, str(seed)))
        self.assertGreater(seen["valo"], 5 * seen["vlo"])
        self.assertGreater(seen["vlo"], 0)
        self.assertEqual(set(seen) - set(WAYS["bhalo"]), set())

    def test_short_shortens_about_as_many_words_as_people_do(self):
        line = "amar order ta kothay ache bolte parben"
        changed = [sum(a != b for a, b in zip(line.split(), v.split()))
                   for seed in range(400) for v in variants(line, "short", 1, str(seed))]
        self.assertEqual(len(changed), 400)
        self.assertLessEqual(max(changed), 3)
        self.assertAlmostEqual(changed.count(1) / 400, .85, delta=.06)

    def test_oder_can_mean_order_but_never_the_other_way(self):
        seen = {w for seed in range(300) for v in variants("oder order", "spelling", 2, str(seed)) for w in [tuple(v.split())]}
        self.assertEqual({first for first, _ in seen}, {"oder"})
        self.assertIn("oder", {second for _, second in seen})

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
                        self.assertTrue(new not in WAYS or new in WAYS[old], v)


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

    def test_two_things_in_one_message(self):
        def cancel(n):
            return {"name": "cancel", "arguments": {"id": n}}
        case = Case("c", "x", tools=["cancel"], args={"id": "1"}, also=[(["cancel"], {"id": "2"})])
        self.assertEqual(judge(case, [cancel("2"), cancel(1)]), "")
        self.assertIn("(id 2) is missing", judge(case, [cancel("1")]))
        self.assertIn("id was '3'", judge(case, [cancel("1"), cancel("2"), cancel("3")]))
        self.assertIn("used pay", judge(case, [cancel("1"), cancel("2"), {"name": "pay"}]))

    def test_kinds_of_mistakes(self):
        pay, wrong = {"name": "pay", "arguments": {"amount": 500}}, {"name": "pay", "arguments": {"amount": 5}}
        for kind, calls in (("", [pay]), ("detail", [wrong]), ("missed", []), ("extra", [pay, {"name": "cancel"}])):
            self.assertEqual(mistake(self.case, calls)[0], kind)
        self.assertEqual(mistake(Case("c", "x"), [pay])[0], "extra")

    def test_no_tool_wanted(self):
        self.assertEqual(judge(Case("c", "x"), []), "")
        self.assertIn("no tool", judge(Case("c", "x"), [{"name": "pay"}]))


def answers(case, style, marks):
    return [Result(case, style, "q", {}, [], "", {"1": "pass", "0": "fail", "e": "error"}[m]) for m in marks]


class Scores(unittest.TestCase):
    def test_right_every_time(self):
        results = answers("a", "typo", "111") + answers("b", "typo", "110")
        s = scores(results)["typo"]
        self.assertEqual((s["always"], round(s["score"], 2)), (.5, .83))
        self.assertIn("Right every time", table(results))
        self.assertNotIn("every time", table(answers("a", "typo", "1") + answers("a", "short", "1")))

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

    def test_the_agent_can_be_a_python_function(self):
        food = Path(FOOD).read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / "shagred.toml"
            def go(code, line='python = "my_agent.py:answer"'):
                (Path(d) / "my_agent.py").write_text(code)
                file.write_text(food.replace("[agent]", f"[agent]\n{line}"))
                return quiet("run", str(file), "--per-style", "1", "--out", d)
            code, out, _ = go("from shagred.demo import answer")
            self.assertEqual(code, 0)
            self.assertRegex(out, r"English +6/6 +100%")
            code, _, err = go("def answer(message):\n    raise RuntimeError('no key')")  # a crash is not a wrong answer
            self.assertEqual(code, 2)
            self.assertIn("RuntimeError: no key", err)
            self.assertEqual(go("def answer(message):\n    return 'hello'")[0], 2)
            for code, line, wrong in (("x = 1", 'python = "my_agent.py:answer"', "no function called answer"),
                                      ("import nothing_like_this", 'python = "my_agent.py:answer"', "could not start"),
                                      ("x = 1", 'python = "other.py:answer"', "no such file"),
                                      ("x = 1", 'python = "answer"', "no such file")):
                status, _, err = go(code, line)
                self.assertEqual(status, 2)
                self.assertIn(wrong, err)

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

    def test_the_same_action_twice_is_wrong(self):
        send = {"name": "send", "arguments": {"to": "1", "amount": "500"}}
        case = Case("c", "x", tools=["send"], args={"to": "1", "amount": "500"})
        self.assertEqual(mistake(case, [send])[0], "")
        self.assertEqual(mistake(case, [send, send])[0], "extra")
        note = {"name": "send", "arguments": {"to": "1", "amount": 500, "note": "hi"}}
        self.assertEqual(mistake(case, [send, note])[0], "extra")
        twice = Case("c", "x", tools=["send"], args=case.args, also=[(["send"], dict(case.args))])
        self.assertEqual(mistake(twice, [send, send])[0], "")
        look = Case("c", "x", tools=["search"])
        rice, oil = ({"name": "search", "arguments": {"query": q}} for q in ("rice", "oil"))
        self.assertEqual(mistake(look, [rice, oil])[0], "")
        self.assertEqual(mistake(look, [rice, rice])[0], "extra")
        self.assertEqual(mistake(Case("c", "x", tools=["search"], allow=["search"]), [rice, rice])[0], "")

    def test_report_shows_tool_calls_for_a_failure(self):
        expected = {"tool": ["order_status"], "args": {"order_id": "<wanted>"}}
        actual = [{"name": "order_status", "arguments": {"order_id": "<wrong>"}}]
        right = [{"name": "order_status", "arguments": {"order_id": "<wanted>"}}]
        failed = Result("order", "typo", "oder kothay?", expected, actual, "", "fail", "wrong order")
        english = Result("order", "english", "Where is <wanted>?", expected, right, "", "pass")
        other = Result("other", "english", "Another question", {}, [], "", "pass")
        for results, has_english in (([failed, other, english], True), ([failed, other], False)):
            html = page(results, "Report")
            panel, = re.findall(r"<details>(.*?)</details>", html, re.DOTALL)
            self.assertRegex(panel, r"(?s)Expected calls.*&lt;wanted&gt;.*Actual calls.*&lt;wrong&gt;")
            self.assertNotRegex(panel, r"<wanted>|<wrong>")
            self.assertNotIn("Another question", panel)
            self.assertEqual("English example" in panel, has_english)
            if has_english:
                self.assertRegex(panel, r"(?s)English example \(right\).*Where is &lt;wanted&gt;\?.*order_status.*&lt;wanted&gt;")


class Workflow(unittest.TestCase):
    """Long tests: stop, go on, try the connection first, and see what a fix did."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        self.file, self.left = str(self.dir / "shagred.toml"), self.dir / "unfinished.jsonl"
        Path(self.file).write_text(Path(FOOD).read_text(encoding="utf-8").replace("[agent]", '[agent]\npython = "my_agent.py:answer"'))

    def agent(self, code):
        """An agent that writes down every message it gets."""
        (self.dir / "my_agent.py").write_text("from pathlib import Path\nfrom shagred.demo import answer as right\n"
                                              "log = Path(__file__).with_name('asked.txt')\n" + code)

    def asked(self):
        log = self.dir / "asked.txt"
        lines = log.read_text().splitlines() if log.exists() else []
        log.unlink(missing_ok=True)
        return lines

    def go(self, *more):
        return quiet("run", self.file, "--per-style", "1", "--workers", "1", "--out", str(self.dir), *more)

    NOTE = "def answer(message):\n    with log.open('a') as f:\n        f.write(message + '\\n')\n"

    def test_going_on_asks_only_what_has_no_answer(self):
        self.agent(self.NOTE + "    assert 'cancel' not in message, 'busy'\n    return right(message)")
        code, _, err = self.go()
        self.assertEqual((code, len(self.asked())), (0, 36))
        self.assertIn("--resume", err)
        kept = self.left.read_text().splitlines()
        self.left.write_text("\n".join(kept) + '\n{"case": "cut o')  # the computer stopped while writing
        self.agent(self.NOTE + "    return right(message)")
        self.assertEqual(self.go("--resume", "--url", "http://localhost:9/")[0], 2)  # another agent: its answers can't be mixed
        code, out, _ = self.go("--resume")
        again = self.asked()
        self.assertEqual((code, len(again)), (0, 36 - (len(kept) - 1)))
        self.assertIn(f"{len(kept) - 1} already answered", out)
        self.assertFalse(self.left.exists())
        together = json.loads((self.dir / "results.json").read_text())["results"]
        self.go()
        self.assertEqual(together, json.loads((self.dir / "results.json").read_text())["results"])  # as if it never stopped
        self.assertEqual(self.go("--resume")[0], 2)

    @unittest.skipIf(sys.platform == "win32", "Ctrl+C works in another way there")
    def test_ctrl_c_keeps_the_answers_and_leaves_at_once(self):
        self.agent("import time\ndef answer(message):\n    time.sleep(30 if 'refund' in message else 0)\n    return right(message)")
        test = subprocess.Popen([sys.executable, "-m", "shagred", "run", self.file, "--out", str(self.dir)], stderr=subprocess.PIPE,
                                stdout=subprocess.DEVNULL, env=os.environ | {"PYTHONPATH": os.pathsep.join(sys.path)}, text=True)
        end = time.monotonic() + 15
        while time.monotonic() < end and not (self.left.exists() and len(self.left.read_text().splitlines()) > 4):
            time.sleep(.02)
        test.send_signal(signal.SIGINT)
        self.assertIn("answers are saved", test.communicate(timeout=10)[1])
        self.assertEqual(test.returncode, 130)
        self.assertGreater(len(self.left.read_text().splitlines()), 4)

    def test_an_agent_that_is_off_is_asked_little_and_keeps_the_last_report(self):
        self.agent(self.NOTE + "    return right(message)")
        self.go()
        self.asked()
        before = (self.dir / "results.json").read_text()
        self.agent(self.NOTE + "    raise OSError('off')")
        code, _, err = self.go()
        self.assertEqual((code, len(self.asked())), (2, TRIED_FIRST))
        self.assertIn("OSError: off", err)
        self.assertEqual((self.dir / "results.json").read_text(), before)
        self.assertFalse(self.left.exists())

    def test_async_agents_and_arguments_as_text(self):
        self.agent("import asyncio, json\nlock = asyncio.Lock()\nasync def answer(message):\n    async with lock:\n        await asyncio.sleep(.001)\n"
                   "    calls = [c | {'arguments': json.dumps(c['arguments'])} for c in right(message)['toolCalls']]\n    return {'text': 'ok', 'toolCalls': calls}")
        code, out, _ = self.go("--workers", "4")
        self.assertEqual(code, 0)
        self.assertRegex(out, r"English +6/6 +100%")
        self.agent("import asyncio\nasync def answer(message):\n    await asyncio.sleep(9)")
        self.assertIn("no answer in 0.05 seconds", self.go("--timeout", "0.05")[2])

    def test_check_asks_one_question(self):
        self.agent(self.NOTE + "    return right(message)")
        code, out, _ = quiet("check", self.file)
        self.assertEqual((code, len(self.asked())), (0, 1))
        self.assertRegex(out, r'(?s)order_status \{"order_id": "4512"\}.*The answer is right')
        self.agent("def answer(message):\n    return 'hello'")
        code, _, err = quiet("check", self.file)
        self.assertEqual(code, 2)
        self.assertIn("the answer must look like", err)

    def test_the_next_report_says_what_changed(self):
        self.agent("def answer(message):\n    return {}")
        self.assertNotIn("Last time", self.go()[1])
        self.assertIn("Nothing changed", self.go()[1])
        self.agent("def answer(message):\n    return right(message)")
        self.assertRegex(self.go()[1], r"Last time \(.*\): Banglish 17%\. Now: \d+%\. 5 of 6 cases got better, 0 got worse\.")
        _, cases = load(FOOD)
        worse = change({c.id: {"all banglish": 1.0} for c in cases}, [Result(c.id, "typo", "q", {}, [], "", "fail") for c in cases[:3]])
        self.assertEqual((worse["cases"], worse["worse"], worse["real"]), (3, 3, False))  # 3 cases are too few to be sure

    def test_a_password_in_the_address_is_not_saved(self):
        with demo.server() as url:
            quiet("run", self.file, "--url", url.replace("//", "//me:secret@") + "?key=secret", "--out", str(self.dir))
            self.go("--url", url + "?key=secret")
        self.assertIn(url.rstrip("/"), (self.dir / "results.json").read_text())
        for f in self.dir.glob("*.json*"):
            self.assertNotIn("secret", f.read_text())


@contextlib.contextmanager
def company(*answers):
    """A pretend AI company on this computer. It gives these (status, headers, body) answers, then repeats the last."""
    asked = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            asked.append((dict(self.headers), body))
            status, headers, answer = answers[min(len(asked), len(answers)) - 1]
            data = json.dumps(answer).encode()
            self.send_response(status)
            for k, v in (headers | {"Content-Length": str(len(data))}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=http.serve_forever, args=(.02,), daemon=True).start()
    try:
        yield f"http://127.0.0.1:{http.server_port}/", asked
    finally:
        http.shutdown()
        http.server_close()


USED = [{"name": "pay", "arguments": {"amount": "500"}}]
ANSWERS = {  # the same answer, in the shape each company sends it
    "anthropic": {"stop_reason": "tool_use", "usage": {"input_tokens": 7, "output_tokens": 3}, "content": [
        {"type": "thinking", "thinking": ""}, {"type": "text", "text": "ok"},
        {"type": "tool_use", "id": "1", "name": "pay", "input": {"amount": "500"}}]},
    "openai": {"status": "completed", "usage": {"input_tokens": 7, "output_tokens": 3}, "output": [
        {"type": "reasoning"}, {"type": "message", "content": [{"type": "output_text", "text": "ok"}]},
        {"type": "function_call", "name": "pay", "arguments": '{"amount": "500"}'}]},
    "google": {"usage": {"prompt_tokens": 7, "completion_tokens": 3}, "choices": [{"finish_reason": "tool_calls", "message": {
        "content": "ok", "tool_calls": [{"type": "function", "function": {"name": "pay", "arguments": '{"amount": "500"}'}}]}}]},
}
KEYS = {key: "secret-key" for _, key, _ in COMPANIES.values() if key}


@mock.patch.dict(os.environ, KEYS)
class Models(unittest.TestCase):
    tools = [Tool("pay", "Pays", {"amount": "how much"})]
    case = Case("c", "x", tools=["pay"], args={"amount": 500})

    def model(self, name, url):
        return Model(name, "Be kind", self.tools, url, wait=0)

    def test_every_company_gives_the_same_result(self):
        for name, answer in ANSWERS.items():
            with self.subTest(name), company((200, {}, answer)) as (url, asked):
                model = self.model(f"{name}/big-1", url)
                self.assertEqual(model(self.case, "typo", "pya 500", 5), (USED, "ok"))
                self.assertEqual(model.tokens, {"in": 7, "out": 3})
                headers, body = asked[0]
                self.assertEqual(body["model"], "big-1")
                self.assertIn("pya 500", json.dumps(body))
                self.assertIn("Be kind", json.dumps(body))
                self.assertIn('"required": ["amount"]', json.dumps(body))
                self.assertIn("secret-key", headers.get("Authorization", "") + headers.get("X-Api-Key", ""))
                self.assertNotIn("secret-key", json.dumps(body))

    def test_a_cut_off_or_refused_answer_is_not_counted_as_wrong(self):
        bad = {"anthropic": {"stop_reason": "refusal", "content": []},
               "openai": {"status": "incomplete", "incomplete_details": {"reason": "max_output_tokens"}, "output": []},
               "google": {"choices": [{"finish_reason": "length", "message": {"content": "o"}}]}}
        broken = {"choices": [{"finish_reason": "tool_calls", "message": {"tool_calls": [{"function": {"name": "pay", "arguments": "{"}}]}}]}
        for name, answer in (*bad.items(), ("google", broken), ("google", {}), ("google", [])):
            with self.subTest(answer=answer), company((200, {}, answer)) as (url, _):
                results = run(self.model(f"{name}/m", url), [self.case], 1)
                self.assertEqual({r.status for r in results}, {"error"})

    def test_a_busy_company_is_asked_again(self):
        busy = (429, {"retry-after": "0"}, {})
        with company(busy, (503, {}, {}), (200, {}, ANSWERS["google"])) as (url, asked):
            self.assertEqual(self.model("google/m", url)(self.case, "typo", "x", 5)[0], USED)
            self.assertEqual(len(asked), 3)
        with company(busy) as (url, asked):
            with self.assertRaises(ValueError):
                self.model("google/m", url)(self.case, "typo", "x", 5)
            self.assertEqual(len(asked), 4)

    def test_slow_mode_keeps_under_the_limit(self):
        with company((200, {}, ANSWERS["google"])) as (url, asked):
            model = Model("google/m", "", self.tools, url, per_minute=600)
            start = time.monotonic()
            run(model, [self.case], 1, workers=4)
            self.assertGreaterEqual(time.monotonic() - start, .1 * (len(asked) - 1))
            self.assertGreater(len(asked), 2)

    def test_a_wrong_key_stops_at_once_and_is_never_shown(self):
        with company((401, {}, {"error": {"message": "bad key secret-key"}})) as (url, asked):
            code, out, err = quiet("run", SERVICES, "--model", "openai/m", "--url", url, "--out", "/nonexistent")
        self.assertEqual(code, 2)
        self.assertIn("401", err)
        self.assertNotIn("secret-key", out + err)
        self.assertLess(len(asked), 30)

    def test_the_key_only_goes_to_a_safe_address(self):
        with self.assertRaises(ConfigError):
            self.model("other/m", "http://example.com/chat/completions")
        with self.assertRaises(ConfigError):
            self.model("other/m", "")
        with self.assertRaises(ConfigError):
            self.model("nobody/m", "")
        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": ""}), self.assertRaises(ConfigError):
            self.model("openai/m", "")
        with company((200, {}, ANSWERS["google"])) as (other, stolen), company((302, {"Location": other}, {})) as (url, _):
            with self.assertRaises(ValueError):
                self.model("google/m", url)(self.case, "typo", "x", 5)
            self.assertEqual(stolen, [])

    def test_the_report_says_which_model_and_has_no_key(self):
        with tempfile.TemporaryDirectory() as d, company((200, {}, ANSWERS["google"])) as (url, asked):
            code, out, _ = quiet("run", SERVICES, "--model", "google/m", "--url", url, "--out", d, "--per-style", "1")
            self.assertEqual((code, len(asked)), (0, 300))
            self.assertIn("Asking google/m 300 questions", out)
            about = json.loads((Path(d) / "results.json").read_text())["about"]
            self.assertEqual((about["model"], about["tokens"]), ("google/m", {"in": 2100, "out": 900}))
            for f in Path(d).iterdir():
                self.assertNotIn("secret-key", f.read_text())

    def test_the_questions_are_ready(self):
        apps = []
        for file, count in ((SERVICES, 50), (BENCHMARK, 500)):
            _, cases = load(file)
            apps.append(load_app(file, cases))
            self.assertEqual(len(cases), count)
            self.assertEqual({t.name for t in apps[-1][1]}, {n for c in cases for tools, _ in c.actions for n in tools})
            self.assertTrue(all(c.english for c in cases))
            for case, _, text in questions(cases):
                for value in (v for _, args in case.actions for v in args.values()):
                    if value in case.banglish and (value.isdigit() or value in case.keep):  # they stay as written, in every way of typing
                        self.assertIn(value, text.replace(",", ""))  # English may say 1,135
        self.assertEqual(apps[0], apps[1])  # the same app, so the scores can be compared
        self.assertTrue(apps[0][0])

    def test_mistakes_in_the_tools_are_explained(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "t.toml"
            case = '[[case]]\nid="a"\nbanglish="b"\nexpect={tool="t", args={n="1"}}\n'
            for tool in ('name="t"', 'name="x"\ndescription="d"', 'name="t"\ndescription="d"', 'name="t"\ndescription="d"\nargs={n=5}'):
                f.write_text(f"{case}[[tool]]\n{tool}\n")
                with self.subTest(tool), self.assertRaises(ConfigError):
                    load_app(f, load(f)[1])


class Version(unittest.TestCase):
    def test_the_newest_change_is_about_this_version(self):
        changes = (Path(__file__).parent.parent / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^## (\S+) \(\d{4}-\d\d-\d\d\)$", changes, re.M)[0], __version__)

    def test_the_skill_is_ready(self):
        root = Path(__file__).parent.parent
        skill = (root / "skills/shagred/SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(skill, r"\A---\nname: shagred\ndescription: .{40,90}\n")
        example = re.search(r"```toml\n(.*?)```", skill, re.S)[1]
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "t.toml").write_text(example, encoding="utf-8")
            self.assertEqual(len(load(Path(d) / "t.toml")[1]), 4)


if __name__ == "__main__":
    unittest.main()

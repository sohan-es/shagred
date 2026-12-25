<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo-light.svg" alt="Shagred" width="420">
  </picture>
</h1>

**Test if your AI understands how people really type.**

Your AI agent understands "Where is my order?". Does it understand `amr oder kothay vai`?

In Bangladesh and West Bengal, many people write Bangla in English letters (Banglish), with short forms and spelling mistakes. Shagred takes your own test questions, rewrites them that way, asks your agent, and shows you what it got wrong.

*Shagred (শাগরেদ) is Bangla for "apprentice". This is your apprentice's exam.*

> **Early version.** Banglish only for now, and the spellings come mostly from one kind of website. Corrections are welcome.

## Try it in a minute

You need Python 3.11 or newer and no other packages. The demo needs no AI and no key.

Open a terminal in this folder:

```bash
PYTHONPATH=src python3 -m shagred demo
```

To use the shorter `shagred` command everywhere, install it with `pip install .` or `pipx install .`

The demo asks a pretend food delivery agent, which only looks for words it knows:

```text
How people type                      Right   Score   Likely range
English                            18/18      100%        61-100%
Banglish, neat                     18/18      100%        61-100%
Banglish, other spellings          11/18       61%         26-88%
Banglish, short like in chat        5/18       28%          7-66%
...
Banglish scored lower (English 100%, Banglish 68%, on 6 cases), but this could still be luck. Add more cases to be sure.
```

These numbers only show what a result looks like. They say nothing about real AI models.

## Test your own agent

**1. Make a test file.**

```bash
shagred init shagred.toml
```

**2. Write your questions.** For each one, give a neat Banglish line and say what your agent should do:

```toml
[agent]
url = "http://localhost:8000/chat"

[[case]]
id = "order-status"
english = "Where is my order 4512?"          # optional, to compare with
banglish = "amar order 4512 kothay?"
expect = { tool = "order_status", args = { order_id = "4512" } }
keep = ["Rahim"]                             # optional: names that must not be misspelt

[[case]]
id = "thanks"
banglish = "khabar onek bhalo chilo"
expect = { tool = "" }                       # empty: the agent should use no tool

[[case]]
id = "refund-status"
banglish = "amar refund er taka kobe pabo?"
expect = { tool = ["refund_status", "get_refund"], allow = ["find_customer"] }
```

The last case shows two extras: a list in `tool` means any one of them is right, and tools in `allow` may be used too, such as a search before the real action.

**3. Let Shagred reach your agent.** It sends one POST request for each question:

```json
{ "input": "amr oder 4512 kothay?", "locale": "bn-Latn", "scenarioId": "order-status" }
```

Your agent answers with its reply and the tools it used:

```json
{ "text": "Your order is on the way.", "toolCalls": [{ "name": "order_status", "arguments": { "order_id": "4512" } }] }
```

**4. Run it.**

```bash
shagred make shagred.toml    # only look at the questions
shagred run shagred.toml     # ask your agent and score it
```

> [!WARNING]
> Shagred sends real questions such as "cancel my order". Point it at a test copy of your agent, never at one that can change real orders or money.

## What you get

A folder called `shagred-report`:

| File | What is in it |
|---|---|
| `report.html` | Scores for each way of typing and each case, and every question that was not understood |
| `results.json` | Everything, for your own scripts |
| `failures.jsonl` | Each failed question once, with the right answer and how often it failed, to fix your agent or to check and use as training examples |

## How people type

| Style | Example |
|---|---|
| Neat | `amar order 4512 kothay?` |
| Other spellings | `amr order 4512 kothai?` |
| Short, like in chat | `amr ordr 4512 kothy?` |
| Typing mistakes | `amar ordre 4512 kothay?` |
| Casual words added | `vai amar order 4512 kothay` |

- Spellings come as often as people really use them. In 29,393 real posts, `valo` was written far more often than `vlo` or `bhalo`, so your agent sees it more often too.
- Numbers, codes like `AB-12`, the names in `keep`, and "not" words such as `na` never change, so the right answer stays the same.
- No AI writes the questions. The same `--seed` gives the same questions, so you can compare two versions of your agent.

## How it scores

A question is right when the agent used the expected tool with the expected arguments, and no other tool, except the ones in `allow`. A question the agent did not answer is listed apart and is not counted as wrong.

- **Fair comparison.** Every way of typing is asked the same number of times, English too (`--per-style`, 3 by default). Every case counts the same in the score.
- **Likely range.** Where the score would probably be with many more cases like yours. With 6 cases it is wide. Use 20 or more for a score you can trust.
- **Real or luck?** Shagred says Banglish is harder only when the gap is unlikely to be luck, and never with fewer than 6 cases that have an English line. In simulations with equally good English and Banglish, it was wrong in at most 7 of 100 runs.
- **Changing answers.** AI can answer the same question differently each time. `--repeat 3` asks everything 3 times and shows which answers change. It also costs 3 times as much.

In CI, `--min-score` fails the run when Banglish scores too low, or when any question was not answered:

```bash
shagred run shagred.toml --min-score 85
```

## Limits

- You write the neat Banglish line yourself. Shagred does not translate from English or from Bangla script.
- It checks which tool was used, not how good the reply text is.
- One message at a time, not a whole conversation.
- The spellings were counted in public posts that seem to come mostly from a Bangladeshi technology site. Your customers may type differently.
- Shop words such as `order`, `cancel` and `delivery` were too rare there, so their spellings are our guess. So are the typing mistakes.

## Help make it more real

The most useful help is **how you really type**. If a shop word is missing or looks wrong, change the `GUESSED` list at the top of [`src/shagred/banglish.py`](src/shagred/banglish.py). Please never add real customers' messages, names or phone numbers.

Run the tests with:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

## Similar tools

[LangDrift](https://github.com/RubenGlez/langdrift) checks agents across full languages, and [promptfoo](https://github.com/promptfoo/promptfoo) is a general testing tool for AI apps. Shagred is only about the messy way people type.

## Where the spellings come from

[`spellings.json`](src/shagred/spellings.json) holds 1,778 words and how often each spelling was used, counted from the training part of [BanglaTLit](https://huggingface.co/datasets/aplycaebous/BanglaTLit) (MIT licence). It has only words and counts, no posts. On 1,848 other posts from the same dataset, it knew 88% of the words people used. To build it again, use [`tools/build_spellings.py`](tools/build_spellings.py).

## License

[MIT](LICENSE)

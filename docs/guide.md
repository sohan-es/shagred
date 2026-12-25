# Guide

[Connect your AI](#connect-your-ai) · [The test file](#the-test-file) · [Commands](#commands) · [How people type](#how-people-type) · [How it scores](#how-it-scores) · [Limits](#limits) · [Work on Shagred](#work-on-shagred)

## Connect your AI

Shagred sends one POST request for each question:

```json
{ "input": "amr oder 4512 kothay?", "locale": "bn-Latn", "scenarioId": "order-status" }
```

Your AI answers with its reply and the tools it used:

```json
{ "text": "Your order is on the way.", "toolCalls": [{ "name": "order_status", "arguments": { "order_id": "4512" } }] }
```

`locale` is `en` for the English line and `bn-Latn` for the others.

## The test file

```toml
[agent]
url = "http://localhost:8000/chat"

[[case]]
id = "order-status"
english = "Where is my order 4512?"      # optional, to compare with
banglish = "Rahim er order 4512 kothay?"
expect = { tool = "order_status", args = { order_id = "4512" } }
keep = ["Rahim"]                         # optional: names that must not be misspelt

[[case]]
id = "thanks"
banglish = "khabar onek bhalo chilo"
expect = { tool = "" }                   # empty: the AI should use no tool

[[case]]
id = "refund-status"
banglish = "amar refund er taka kobe pabo?"
expect = { tool = ["refund_status", "get_refund"], allow = ["find_customer"] }
```

A list in `tool` means any one of them is right. Tools in `allow` may be used too, such as a search before the real action.

## Commands

| Command | What it does |
|---|---|
| `shagred demo` | Tries it on a pretend food app |
| `shagred init FILE` | Makes a test file to start from |
| `shagred make FILE` | Only shows the questions, asks nothing |
| `shagred run FILE` | Asks your AI and scores it |

| Option | What it does |
|---|---|
| `--per-style 3` | How many times to ask each question in each way of typing |
| `--repeat 3` | Asks everything 3 times and shows which answers change. It also costs 3 times as much |
| `--seed 2` | Gives other spellings |
| `--min-score 85` | Fails when Banglish scores lower, or when a question was not answered. Useful in CI |
| `--out FOLDER` | Where to save the report |
| `--url`, `--timeout`, `--workers` | Your AI's address, how long to wait, and how many questions at the same time |

The report folder has three files:

| File | What is in it |
|---|---|
| `report.html` | Scores for each way of typing and each case, and every question that was not understood |
| `results.json` | Everything, for your own scripts |
| `failures.jsonl` | Each failed question once, with the right answer and how often it failed, to fix your AI or to check and use as training examples |

## How people type

| Style | Example |
|---|---|
| Neat | `amar order 4512 kothay?` |
| Other spelling | `amr order 4512 kothai?` |
| Short, like in chat | `amr ordr 4512 kothy?` |
| Typing mistake | `amar ordre 4512 kothay?` |
| Casual words | `vai amar order 4512 kothay` |

Spellings come as often as people really use them: `valo` comes far more often than `vlo` or `bhalo`.

Numbers, codes like `AB-12`, the names in `keep`, and "not" words such as `na` never change, so the right answer stays the same.

### Where the spellings come from

[`spellings.json`](../src/shagred/spellings.json) holds 1,778 words and how often each spelling was used, counted in 29,393 real posts from the training part of [BanglaTLit](https://huggingface.co/datasets/aplycaebous/BanglaTLit) (MIT licence). It has only words and counts, no posts. On 1,848 other posts from the same dataset, it knew 88% of the words people used.

## How it scores

A question is right when the AI used an expected tool with the expected arguments, and no other tool except the ones in `allow`. A question the AI did not answer is listed apart and is not counted as wrong.

This is how the pretend food app in the demo scores. It is only an example, not a score of any real AI.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/scores-dark.svg">
  <img src="../assets/scores-light.svg" alt="Demo scores for each way of typing. English and neat Banglish get 100%, short chat style gets the lowest score." width="640">
</picture>

- **Fair comparison.** Every way of typing is asked the same number of times, English too. Every case counts the same in the score.
- **Likely range.** Where the score would probably be with many more cases like yours. With 6 cases it is wide. Use 20 or more for a score you can trust.
- **Real or luck?** Shagred says Banglish is harder only when the gap is unlikely to be luck, and never with fewer than 6 cases that have an English line. In simulations with equally good English and Banglish, it was wrong in at most 7 of 100 runs.

## Limits

- You write the neat Banglish line yourself. Shagred does not translate from English or from Bangla script.
- It checks which tool was used, not how good the reply text is.
- One message at a time, not a whole conversation.
- The posts behind the spellings seem to come mostly from a Bangladeshi technology site. Your customers may type differently.
- Shop words such as `order`, `cancel` and `delivery` were too rare there, so their spellings are our guess. So are the typing mistakes.

## Work on Shagred

It uses only Python's standard library.

```bash
PYTHONPATH=src python3 -m unittest discover -s tests      # run the tests
PYTHONPATH=src python3 -m shagred demo                    # run it without installing
PYTHONPATH=src python3 tools/draw_readme.py               # draw the README pictures again
python3 tools/build_spellings.py BanglaTLit_train.csv     # count the spellings again
```

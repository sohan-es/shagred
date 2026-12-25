# Guide

## Connect your AI

Shagred sends each question as a POST request:

```json
{
  "input": "amr oder 4512 kothay?",
  "locale": "bn-Latn",
  "scenarioId": "order-status"
}
```

Your AI answers with its reply and the tools it used:

```json
{
  "text": "It is on the way.",
  "toolCalls": [
    { "name": "order_status", "arguments": { "order_id": "4512" } }
  ]
}
```

## Write your questions

```toml
[[case]]
id = "order-status"
english = "Where is Rahim's order 4512?"
banglish = "Rahim er order 4512 kothay?"
expect = { tool = "order_status", args = { order_id = "4512" } }
keep = ["Rahim"]
```

| Part | Meaning |
|---|---|
| `english` | Optional, to compare with |
| `keep` | Names that must not be misspelt |
| `tool = ""` | The AI should use no tool |
| `tool = ["a", "b"]` | Any one of them is right |
| `allow = ["search"]` | May be used too. Goes inside `expect` |

## Commands

| Command | What it does |
|---|---|
| `shagred make FILE` | Only shows the questions |
| `shagred run FILE` | Asks your AI and saves a report |
| `--repeat 3` | Asks everything 3 times, to see if answers change |
| `--min-score 85` | Fails below this Banglish score, or when a question was not answered |

`shagred run --help` shows the rest.

## The score

- **Right** means the expected tool, the expected arguments, and no other tool unless you allowed it.
- **Every way of typing** is asked the same number of times, English too.
- **Likely range** shows how sure the score is. Use 20 or more questions.
- **"Could still be luck"** means you need more questions to be sure.

## Limits

- It checks which tool was used, not how good the reply is.
- It tests one message at a time, and does not translate for you.
- The spellings were counted in 29,393 posts that seem to come mostly from one kind of website. Shop words like `order` and all typing mistakes are our guess.

## Work on Shagred

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

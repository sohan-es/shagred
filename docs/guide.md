# Guide

## Connect your AI

Shagred sends each question as a POST request:

```json
{
  "input": "amr oder 4512 kothai?",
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

## Test an AI model by name

No app needed. Shagred asks the model directly and looks at which tool it picks. It never runs the tools.

```bash
export OPENAI_API_KEY=...
shagred run questions/services.toml --model openai/MODEL-NAME
```

[`questions/services.toml`](../questions/services.toml) has 50 questions for a made-up app. With `--per-style 1` that is 300 questions to the model. **The company charges you for them.**

| Company | Write | Key |
|---|---|---|
| Anthropic | `anthropic/NAME` | `ANTHROPIC_API_KEY` |
| OpenAI | `openai/NAME` | `OPENAI_API_KEY` |
| Google | `google/NAME` | `GEMINI_API_KEY` |
| Ollama, on your computer | `ollama/NAME` | none |
| Others that use "chat completions" | `other/NAME --url https://...` | `SHAGRED_API_KEY` |

Your own file needs a `prompt` under `[agent]` and a `[[tool]]` for each thing the model can do, as in that file. Shagred reads the key from the environment, and never saves or shows it.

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
- The spellings were counted in real posts and shop reviews. The typing mistakes, `booking` and `appointment` are our guess.
- With `--model`, only the model's first step counts.

## Where the spellings come from

We counted words in 77,170 real posts. Shagred has only the words and counts, never a post.

| Collection | Authors | Licence |
|---|---|---|
| [BanglaTLit](https://huggingface.co/datasets/aplycaebous/BanglaTLit) | Fahim et al. | MIT |
| [BnSentMix](https://huggingface.co/datasets/aplycaebous/BnSentMix) | Alam et al. | MIT |
| [EComReviews-BD](https://data.mendeley.com/datasets/77dpfy4h9p/1) | Haque et al. | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [Bangla and Banglish E-Commerce Reviews](https://data.mendeley.com/datasets/n4n5y34p3s/1) | Shakil and Talukder | CC BY 4.0 |
| [Multilabel Sentiment and Emotion Dataset](https://data.mendeley.com/datasets/rzjfg7t9kf/1) | Rashid et al. | CC BY 4.0 |

## Work on Shagred

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

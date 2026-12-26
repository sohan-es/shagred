<h1><picture><source media="(prefers-color-scheme: dark)" srcset="../assets/title-guide-dark.svg"><img src="../assets/title-guide-light.svg" alt="Guide"></picture></h1>

| I want to | Go to |
|---|---|
| Let my coding agent do it | [`/shagred`](#shagred-for-coding-agents) |
| Test my own app | [Connect your AI](#connect-your-ai), then [write your questions](#write-your-questions) |
| Test a model such as GPT or Claude | [Test an AI model by name](#test-an-ai-model-by-name) |
| See every command | [Commands](#commands) |
| Understand my result | [The score](#the-score) and [limits](#limits) |

## /shagred for coding agents

```bash
npx skills add sohan-es/shagred
```

Then type `/shagred` in Claude Code, or ask Cursor, Codex and others to test your AI with Shagred. This needs [Node](https://nodejs.org). Without it, copy [`skills/shagred`](../skills/shagred) into `~/.claude/skills/`.

It reads your app, writes the questions, asks you before it sends anything, and explains the result. [Read what it is told to do](../skills/shagred/SKILL.md).

## Connect your AI

**As a Python function.** The easiest way. Put `python = "my_agent.py:answer"` under `[agent]`:

```python
def answer(message):
    # ask your AI here, but don't run the tools
    return {"text": "It is on the way.", "toolCalls": [{"name": "order_status", "arguments": {"order_id": "4512"}}]}
```

An `async def` works too. It is called up to 4 times at once: add `--workers 1` if your code can't do that. `--timeout` stops only an async function.

**With a web address,** for any language. Put `url = "http://localhost:8000/chat"` there instead. Shagred sends each question as a POST request:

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

**Then try it.** `shagred check shagred.toml` asks one question and shows what came back.

## Write your questions

`shagred init shagred.toml` makes a file to start from. Change the questions to your own, then run `shagred run shagred.toml`.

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
| `also = { tool = "..." }` | The message asks for a second thing, and both must be done. Goes inside `expect` |

## Test an AI model by name

No app needed. Shagred asks the model directly and looks at which tool it picks. It never runs the tools.

```bash
export OPENAI_API_KEY=...
shagred run questions/services.toml --model openai/MODEL-NAME
```

[`questions/services.toml`](../questions/services.toml) has 50 questions for a made-up app. [`questions/benchmark.toml`](../questions/benchmark.toml) has the 500 behind our [scores](scores.md). Each question is asked in 6 ways, so with `--per-style 1` that is 300 or 3000 questions to the model. **The company charges you for them.** For a free key with a limit, add `--per-minute 12`.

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
| `shagred init FILE` | Makes a test file to start from |
| `shagred check FILE` | Asks your AI one question, to see if it works |
| `shagred make FILE` | Only shows the questions |
| `shagred run FILE` | Asks your AI and saves a report |
| `--resume` | Goes on with a test that stopped, and asks only what has no answer yet |
| `--repeat 3` | Asks everything 3 times, to see if answers change |
| `--min-score 85` | Fails below this Banglish score, or when a question was not answered |

`shagred run --help` shows the rest.

**If a test stops,** nothing is lost: use the same command with `--resume`. Do that only if you did not change your AI, because old and new answers are put together.

**After a fix,** run the same command again without it. You see how the score changed, and if that could be luck.

**On every change in GitHub,** with your key as a secret:

```yaml
- run: pip install git+https://github.com/sohan-es/shagred
- run: shagred run shagred.toml --per-style 1 --min-score 85
```

## The score

| In the report | Meaning |
|---|---|
| **Right** | The expected tool, the expected arguments, no other tool unless you allowed it, and nothing done twice |
| **Every way of typing** | Each is asked the same number of times, English too |
| **Likely range** | How sure the score is. Use 20 or more questions |
| **Right every time** | Shows up when each question is asked more than once, for example with `--repeat 3`. An AI can be right once and wrong the next time |
| **Kinds of mistakes** | Doing something the user did not ask for is worse than doing nothing, so they are counted apart |
| **"Could still be luck"** | You need more questions to be sure |

## Limits

- It checks which tool was used, not how good the reply is.
- It tests one message at a time, and does not translate for you.
- The spellings were counted in real posts and shop reviews. The typing mistakes, `booking`, `appointment` and the words for amounts (`sare`, `arai`, `dersho`, `pach`, `sho`) are our guess.
- With `--model`, only the model's first step counts.

## More

[Where the spellings come from](../CREDITS.md) · [How to help](../CONTRIBUTING.md)

---
name: shagred
description: Test if your AI understands Banglish and messy typing
argument-hint: "[path to the AI app]"
license: MIT
---

# Shagred

Shagred rewrites each test question in 5 ways of typing Banglish, asks the user's AI, and checks which **tool** it used and with which **arguments**. It does not judge how nice the reply is.

App to test: $ARGUMENTS (if empty, look for it in this project).

## Rules

1. **Never let a test do something real.** Questions say things like "cancel my order" and "send 500 taka". Record which tool the AI picked; do not run it.
2. **Ask before the first run.** Say how many questions go to which AI, and that the company may charge for them. Wait for a yes.
3. **Never change an expected answer to raise the score.** Change it only when it is truly wrong, and say so.
4. Never put keys, or real customers' messages, names or phone numbers, in the test file.

## 1. Install

Run `shagred --version`. If it is missing or older than 0.3.0, ask the user, then install it (Python 3.11 or newer):

```bash
pip install --upgrade git+https://github.com/sohan-es/shagred
```

If pip says "externally managed", use `pipx install --force` with the same address.

## 2. Find the AI

Read the code and find: the call to the model, the system prompt, and every tool with its arguments. Tell the user in one or two lines what you found.

If the AI has no tools and only writes text, stop and say that Shagred can't score it yet.

## 3. Connect it

Write a small `shagred_agent.py` next to the test file. Use the app's **own** prompt, model and tool list (import them, don't copy them), but return the tool calls instead of running them:

```python
import json

from my_app import SYSTEM_PROMPT, TOOLS, client, MODEL  # the real ones


def answer(message: str) -> dict:
    reply = client.chat.completions.create(
        model=MODEL, tools=TOOLS,
        messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": message}],
    ).choices[0].message
    calls = [{"name": c.function.name, "arguments": json.loads(c.function.arguments)} for c in reply.tool_calls or []]
    return {"text": reply.content or "", "toolCalls": calls}
```

An `async def answer` works too. Only the first step of the AI is tested this way. If the AI must look something up first, list that tool in `allow`.

An app in another language, or one that is already a **test copy**, can use `url = "http://localhost:8000/chat"` instead. It gets `{"input": "..."}` as a POST and must answer `{"text": "...", "toolCalls": [{"name": "...", "arguments": {}}]}`.

## 4. Write the questions

Write `shagred.toml` with **20 or more** cases, because fewer can't tell luck from a real problem:

```toml
[agent]
python = "shagred_agent.py:answer"

[[case]]
id = "order-status"
english = "Where is Rahim's order 4512?"
banglish = "Rahim er order 4512 kothay?"
expect = { tool = "order_status", args = { order_id = "4512" } }
keep = ["Rahim"]                       # names that must not be misspelt

[[case]]
id = "do-not-cancel"                   # the opposite of a tool: easy to get wrong
english = "Don't cancel order 4512, I will take it"
banglish = "order 4512 cancel korben na, ami nibo"
expect = { tool = "" }                 # no tool

[[case]]
id = "refund-after-check"
english = "I want a refund for order 7781"
banglish = "order 7781 er taka ferot chai"
expect = { tool = "get_refund", args = { order_id = "7781" }, allow = ["order_status"] }

[[case]]
id = "thanks"
english = "The food is good, thank you"
banglish = "khabar onek bhalo chilo, dhonnobad"
expect = { tool = "" }
```

- Cover every tool at least twice, and make about 1 in 5 cases need **no** tool: thanks, a question, "don't do it".
- Test amounts in words (`der hajar` is 1,500, `arai hajar` is 2,500, `sare sat sho` is 750) if the app handles money.
- Write neat, everyday Banglish with every needed detail in it. Don't add spelling mistakes: Shagred does that.
- Only put arguments in `args` that the message really says. A free-text argument can be worded in many ways, so leave it out.

Run `shagred make shagred.toml --per-style 1` and read the lines. Then show the user the Banglish next to the English, and ask them to correct anything that sounds wrong. If they don't read Bangla, say that nobody has checked it.

## 5. Run

Every case is asked in 6 ways (English and 5 kinds of Banglish), so 20 cases with `--per-style 1` are 120 questions. Say the number, get the yes, then ask one question first, and everything only if that works:

```bash
shagred check shagred.toml
shagred run shagred.toml --per-style 1
```

If it stops or answers are missing, fix the cause and add `--resume`: only the questions without an answer are asked. Use `--workers 1` for an app that can't answer two people at once.

## 6. Explain

Read `shagred-report/results.json` (`scores`, `gap`) and `shagred-report/failures.jsonl`. Tell the user, in short plain words:

- The English score, the Banglish score and the weakest way of typing
- Whether the gap is real or could be luck: use `gap.real`, don't guess
- The worst mistakes first: actions nobody asked for, then wrong details, then nothing done
- 3 to 5 real examples, with what the AI did and what it should do
- Where the full report is: `shagred-report/report.html`

A mistake that also happens in English is not about Banglish. Say so.

## 7. Fix

Offer a fix, and make it only if the user agrees. Try the smallest first:

1. Clearer tool descriptions, and which details each tool needs
2. A few lines in the system prompt: customers write Bangla in English letters, with short forms and mistakes; ask when an amount or number is unclear; "na" can mean don't
3. A stronger model

Don't copy test questions into the prompt: the score would go up, but the AI would not be better. After the fix, run again with new spellings, `--seed 2`, and without `--resume`. It says how the score changed since the last run, and if that could be luck. Each run costs the same again, so ask first.

To keep it working, offer a check in CI: `shagred run shagred.toml --per-style 1 --min-score 85`.

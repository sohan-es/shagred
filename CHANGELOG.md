<h1><picture><source media="(prefers-color-scheme: dark)" srcset="assets/title-changes-dark.svg"><img src="assets/title-changes-light.svg" alt="What changed"></picture></h1>

Update to the newest version, then check which one you have:

```bash
pip install --upgrade git+https://github.com/sohan-es/shagred
shagred --version
```

## 0.3.0 (2026-12-27)

- **Stop and go on.** Every answer is saved when it arrives. After Ctrl+C, a crash or no money left, add `--resume`: only the questions without an answer are asked
- **`shagred check FILE`** asks your AI one question, to see if the connection works
- **See what a fix did.** The next test says how the score changed since the last one, and if that could be luck
- The test shows how far it is and how long it still takes
- When your AI is off, the test stops after 5 questions and keeps your last report
- Async Python functions work, and so do tool arguments given as text

## 0.2.2 (2026-12-27)

- One way to add `/shagred`, for every coding agent: `npx skills add sohan-es/shagred`. It replaces the Claude Code plugin

## 0.2.1 (2026-12-27)

- `/shagred` has one short line in the menu

## 0.2.0 (2026-12-27)

- `/shagred` for Claude Code and other coding agents: it writes the test for your app, asks before it sends anything, and explains the result
- Your AI can be a Python function: `python = "my_agent.py:answer"`. No web address needed
- New look for the main page

## 0.1.1 (2026-12-26)

- The main page shows the scores of 9 AIs as a chart
- Every version has its own list of changes

## 0.1.0 (2026-12-26)

- The first version: test your own AI, or a model by name
- Scores of 9 AIs on 500 questions

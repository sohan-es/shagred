<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo-light.svg" alt="Shagred, a Banglish benchmark for LLMs" width="420">
  </picture>
</h1>

[![Tests](https://img.shields.io/github/actions/workflow/status/sohan-es/shagred/test.yml?branch=main&label=tests&style=flat-square&labelColor=052522)](https://github.com/sohan-es/shagred/actions/workflows/test.yml)
[![Version](https://img.shields.io/github/v/release/sohan-es/shagred?label=version&color=0a8f7a&style=flat-square&labelColor=052522)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-0a8f7a?style=flat-square&labelColor=052522)](LICENSE)
[![Benchmark: 9 AIs, 500 questions](https://img.shields.io/badge/benchmark-9%20AIs%2C%20500%20questions-0a8f7a?style=flat-square&labelColor=052522)](https://sohan-es.github.io/shagred/)

**A Banglish benchmark for LLMs, and a tool to test your own AI.**

Your AI understands "Where is my order?". Does it understand `amr oder kothai vai`?

Many people write Bangla in English letters (Banglish), with short forms and spelling mistakes. Shagred rewrites your test questions that way, asks your AI, and shows what it got wrong.

*Shagred (শাগরেদ) is Bangla for "apprentice". This is your apprentice's exam.*

## Which AI understands Banglish?

<a href="https://sohan-es.github.io/shagred/">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/scores-dark.svg">
    <img src="assets/scores-light.svg" alt="Banglish scores: Claude Sonnet 5.6 99.5%, GPT-6.2 Sol 99.1%, Mistral 5 Nano 93.6%, Gemma 4 93.6%, GPT-6 Luna 92.7%, Claude Haiku 5.5 90.0%, Qwen 4 87.7%, gpt-oss 66.5%, Llama 3.1 38.4%" width="760">
  </picture>
</a>

500 questions, asked in English and in 5 ways of typing Banglish. AI wrote them, and a person checked 30. **[See the real mistakes](https://sohan-es.github.io/shagred/)** or [how we tested](docs/scores.md).

## Try it

You need Python 3.11 or newer. The demo needs no AI and no key.

```bash
pip install git+https://github.com/sohan-es/shagred
shagred demo
```

## Test your own AI

Make a test file with `shagred init shagred.toml`, then write your questions and what your AI should do:

```toml
[agent]
url = "http://localhost:8000/chat"

[[case]]
id = "order-status"
english = "Where is my order 4512?"
banglish = "amar order 4512 kothay?"
expect = { tool = "order_status", args = { order_id = "4512" } }
```

```bash
shagred run shagred.toml
```

You get a score for each way of typing, and a list of every question your AI missed. The [guide](docs/guide.md) shows how to connect your AI.

> [!WARNING]
> Shagred sends real questions such as "cancel my order". Use a test copy of your AI.

## More

| Page | What is in it |
|---|---|
| [Guide](docs/guide.md) | Connect your AI, write questions, read the score |
| [Scores](docs/scores.md) | How 9 AIs did in English and in Banglish |
| [What changed](CHANGELOG.md) | Every version, and how to update |
| [How to help](CONTRIBUTING.md) | Send a spelling, report a bug, change the code |
| [Security](SECURITY.md) | Report a security problem privately |
| [Credits](CREDITS.md) | Where the spellings come from |

Shagred is new and only knows Banglish for now. The best help is **how you really type**.

[MIT license](LICENSE)

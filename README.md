<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
  <img src="assets/logo-light.svg" alt="Shagred, a Banglish benchmark for LLMs" width="360">
</picture>

[![Tests](https://img.shields.io/github/actions/workflow/status/sohan-es/shagred/test.yml?branch=main&label=tests&style=flat-square&labelColor=052522)](https://github.com/sohan-es/shagred/actions/workflows/test.yml) [![Version](https://img.shields.io/github/v/release/sohan-es/shagred?label=version&color=0a8f7a&style=flat-square&labelColor=052522)](CHANGELOG.md) [![License: MIT](https://img.shields.io/badge/license-MIT-0a8f7a?style=flat-square&labelColor=052522)](LICENSE) [![See the real mistakes](https://img.shields.io/badge/see%20the%20real%20mistakes-0a8f7a?style=flat-square)](https://sohan-es.github.io/shagred/) [![How we tested](https://img.shields.io/badge/how%20we%20tested-0a8f7a?style=flat-square)](docs/scores.md)

<br>

<a href="https://sohan-es.github.io/shagred/">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/card-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="assets/card-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="assets/card-dark.svg">
    <img src="assets/card-light.svg" alt="Which AI understands Banglish, Bangla typed in English letters? Banglish scores: Claude Sonnet 5.6 99.5%, GPT-6.2 Sol 99.1%, Mistral 5 Nano 93.6%, Gemma 4 93.6%, GPT-6 Luna 92.7%, Claude Haiku 5.5 90.0%, Qwen 4 87.7%, gpt-oss 66.5%, Llama 3.1 38.4%. 500 questions, AI wrote them, and a person checked 30." width="100%">
  </picture>
</a>

</div>

<br>

### Try it

You need Python 3.11 or newer. The demo needs no AI and no key.

```bash
pip install git+https://github.com/sohan-es/shagred
shagred demo
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/demo-dark.svg">
  <img src="assets/demo-light.svg" alt="Example result of shagred demo, a pretend food app: English 100%, short like in chat 56%, typing mistakes 50%" width="560">
</picture>

### Let your coding agent do it

In Claude Code:

```
/plugin install shagred --marketplace sohan-es/shagred
/shagred
```

For Cursor, Codex and others: `npx skills add sohan-es/shagred`

It finds your AI's tools, writes the questions, **asks you before it sends anything**, and explains what your AI got wrong.

### Test your own AI by hand

Run `shagred init shagred.toml`, then write your questions and what your AI should do:

```toml
[agent]
python = "my_agent.py:answer"   # or url = "http://localhost:8000/chat"

[[case]]
id = "order-status"
english = "Where is my order 4512?"
banglish = "amar order 4512 kothay?"
expect = { tool = "order_status", args = { order_id = "4512" } }
```

```bash
shagred run shagred.toml
```

You get a score for each way of typing, and every question your AI missed. The [guide](docs/guide.md) shows how to connect your AI.

> [!WARNING]
> Shagred sends real questions such as "cancel my order". Use a test copy of your AI.

### Help

Shagred is new and only knows Banglish for now. The best help is [how you really type](CONTRIBUTING.md).

<br>

<div align="center">

[Guide](docs/guide.md) &nbsp;·&nbsp; [Scores](docs/scores.md) &nbsp;·&nbsp; [What changed](CHANGELOG.md) &nbsp;·&nbsp; [Security](SECURITY.md) &nbsp;·&nbsp; [Credits](CREDITS.md) &nbsp;·&nbsp; [MIT license](LICENSE)

<sub>Shagred (শাগরেদ) is Bangla for "apprentice". This is your apprentice's exam.</sub>

</div>

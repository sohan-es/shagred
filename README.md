<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
  <img src="assets/logo-light.svg" alt="Shagred, a Banglish benchmark for LLMs" width="360">
</picture>

**Shagred is a free tool that tests if your AI understands Banglish.**<br>
Banglish is Bangla typed in English letters, like "amr oder kothai vai".

[![Tests](https://img.shields.io/github/actions/workflow/status/sohan-es/shagred/test.yml?branch=main&label=tests&style=flat-square&labelColor=052522)](https://github.com/sohan-es/shagred/actions/workflows/test.yml) [![Version](https://img.shields.io/github/v/release/sohan-es/shagred?label=version&color=0a8f7a&style=flat-square&labelColor=052522)](CHANGELOG.md) [![License: MIT](https://img.shields.io/badge/license-MIT-0a8f7a?style=flat-square&labelColor=052522)](LICENSE) [![See the real mistakes](https://img.shields.io/badge/see%20the%20real%20mistakes-0a8f7a?style=flat-square)](https://sohan-es.github.io/shagred/) [![How we tested](https://img.shields.io/badge/how%20we%20tested-0a8f7a?style=flat-square)](docs/scores.md)

</div>

### What is it for?

Many people in Bangladesh write to apps in Banglish, and everyone spells it differently. An AI that is good in English can still get it wrong. These are real mistakes from our test, in a made-up app:

| Someone types | They want | The AI did |
|---|---|---|
| order 3309 bad dye den | Cancel the order | **Refunded it** (GPT-6 Luna) |
| bidyt bill arai hajar taka diye den | Pay a 2,500 taka bill | **Paid 1,500 taka** (Gemma 4) |
| order 4512 cancel korben na, ami nibo | **Don't** cancel the order | **Cancelled it** (Claude Haiku 5.5) |

Shagred helps you find mistakes like these before your users do.

### Who is it for?

| You | What you get |
|---|---|
| **Build a chatbot or AI agent** for people in Bangladesh | A score for your AI, and every message it got wrong |
| **Are choosing an AI model** | [The scores of 9 AIs](docs/scores.md), side by side |
| **Study Bangla and AI** | [500 open test questions](questions/benchmark.toml) |

### How does it work?

1. **You write a message** and what your AI should do, such as "cancel order 3309".
2. **Shagred rewrites it** the way people type: other spellings, short forms, typing mistakes and casual words.
3. **It asks your AI** and checks if it did the right thing.
4. **You get a report** with the score and every mistake.

It checks what your AI does, such as cancel or pay. It can't score an AI that only chats.

### How good are today's AIs?

<a href="https://sohan-es.github.io/shagred/">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/card-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="assets/card-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="assets/card-dark.svg">
    <img src="assets/card-light.svg" alt="Which AI understands Banglish, Bangla typed in English letters? Banglish scores: Claude Sonnet 5.6 99.5%, GPT-6.2 Sol 99.1%, Mistral 5 Nano 93.6%, Gemma 4 93.6%, GPT-6 Luna 92.7%, Claude Haiku 5.5 90.0%, Qwen 4 87.7%, gpt-oss 66.5%, Llama 3.1 38.4%. 500 questions, AI wrote them, and a person checked 30." width="100%">
  </picture>
</a>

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

### Test your own AI

**The easy way:** let your coding agent do it. Add the skill, then type `/shagred` in Claude Code, or ask Cursor, Codex and others to test your AI with Shagred. It asks you before it sends anything.

```bash
npx skills add sohan-es/shagred
```

**By hand:** make a test file, write your messages in it, and run it. The [guide](docs/guide.md) shows how.

```bash
shagred init shagred.toml
shagred run shagred.toml
```

> [!WARNING]
> Shagred sends real messages such as "cancel my order". Use a test copy of your AI.

### Help

Shagred is new and only knows Banglish for now. The best help is [how you really type](CONTRIBUTING.md).

<br>

<div align="center">

[Guide](docs/guide.md) &nbsp;·&nbsp; [Scores](docs/scores.md) &nbsp;·&nbsp; [What changed](CHANGELOG.md) &nbsp;·&nbsp; [Security](SECURITY.md) &nbsp;·&nbsp; [Credits](CREDITS.md) &nbsp;·&nbsp; [MIT license](LICENSE)

<sub>Shagred (শাগরেদ) is Bangla for "apprentice". This is your apprentice's exam.</sub>

</div>

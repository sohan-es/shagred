<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
  <img src="assets/logo-light.svg" alt="Shagred, a Banglish benchmark for LLMs" width="360">
</picture>

[![Tests](https://img.shields.io/github/actions/workflow/status/sohan-es/shagred/test.yml?branch=main&label=tests&style=flat-square&labelColor=052522)](https://github.com/sohan-es/shagred/actions/workflows/test.yml) [![Version](https://img.shields.io/github/v/release/sohan-es/shagred?label=version&color=0a8f7a&style=flat-square&labelColor=052522)](CHANGELOG.md) [![License: MIT](https://img.shields.io/badge/license-MIT-0a8f7a?style=flat-square&labelColor=052522)](LICENSE) [![See the real mistakes](https://img.shields.io/badge/see%20the%20real%20mistakes-0a8f7a?style=flat-square)](https://sohan-es.github.io/shagred/) [![Test your AI](https://img.shields.io/badge/test%20your%20AI-0a8f7a?style=flat-square)](#test-your-ai)

<br>

<a href="docs/guide.md">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/about-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="assets/about-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="assets/about-dark.svg">
    <img src="assets/about-light.svg" alt="Does your AI understand Banglish? Banglish is Bangla (Bengali) typed in English letters. Everyone spells it differently, so AIs can get it wrong. Shagred is a free tool that finds those mistakes. Real mistakes, in a made-up app: for 'order 3309 bad dye den' (cancel the order) GPT-6 Luna refunded it. For 'bidyt bill arai hajar taka diye den' (pay a 2,500 taka bill) Gemma 4 paid 1,500 taka. For 'order 4512 cancel korben na, ami nibo' (don't cancel the order) Claude Haiku 5.5 cancelled it. How it works: 1. You write a message, and what your AI should do. 2. Shagred rewrites it with other spellings, short forms and typos. 3. Your AI answers and Shagred checks what it did. 4. You get a report with a score and every mistake. A real example: 'order 3309 bad diye den', typed in 5 ways. GPT-6 Luna cancelled the order 3 times, refunded it once and only looked it up once. Who it is for: people who build a chatbot, choose an AI or study Bangla." width="100%">
  </picture>
</a>

<br><br>

<a href="https://sohan-es.github.io/shagred/">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/card-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="assets/card-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="assets/card-dark.svg">
    <img src="assets/card-light.svg" alt="Which AI understands Banglish? Banglish scores: Claude Sonnet 5.6 99.5%, GPT-6.2 Sol 99.1%, Mistral 5 Nano 93.6%, Gemma 4 93.6%, GPT-6 Luna 92.7%, Claude Haiku 5.5 90.0%, Qwen 4 87.7%, gpt-oss 66.5%, Llama 3.1 38.4%. 500 questions, AI wrote them, and a person checked 30." width="100%">
  </picture>
</a>

</div>

<br>

<h3><picture><source media="(prefers-color-scheme: dark)" srcset="assets/title-try-dark.svg"><img src="assets/title-try-light.svg" alt="Try it"></picture></h3>

You need Python 3.11 or newer. The demo needs no AI and no key.

```bash
pip install git+https://github.com/sohan-es/shagred
shagred demo
```

If pip says "externally managed", as on a new Ubuntu, write `pipx install` instead of `pip install`.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/demo-dark.svg">
  <img src="assets/demo-light.svg" alt="Example result of shagred demo, a pretend food app: English 100%, short like in chat 56%, typing mistakes 50%" width="560">
</picture>

<h3 id="test-your-ai"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/title-test-dark.svg"><img src="assets/title-test-light.svg" alt="Test your own AI"></picture></h3>

**The easy way:** let your coding agent do it. Add the skill, then type `/shagred` in Claude Code, or ask Cursor, Codex and others to test your AI with Shagred. It asks you before it sends anything. Shagred checks what your AI does, such as cancel or pay, so it can't score an AI that only chats.

```bash
npx skills add sohan-es/shagred
```

**By hand:** make a test file, write your messages in it, and run it. The [guide](docs/guide.md) shows how.

```bash
shagred init shagred.toml    # make a test file
shagred check shagred.toml   # ask one question, to see if it works
shagred run shagred.toml     # ask everything
```

> [!WARNING]
> Shagred sends real messages such as "cancel my order". Use a test copy of your AI.

<h3><picture><source media="(prefers-color-scheme: dark)" srcset="assets/title-contribute-dark.svg"><img src="assets/title-contribute-light.svg" alt="Help"></picture></h3>

Shagred is new and only knows Banglish for now. The best help is [how you really type](CONTRIBUTING.md).

<br>

<div align="center">

[Guide](docs/guide.md) &nbsp;·&nbsp; [How we tested](docs/scores.md) &nbsp;·&nbsp; [500 questions](questions/benchmark.toml) &nbsp;·&nbsp; [What changed](CHANGELOG.md) &nbsp;·&nbsp; [Security](SECURITY.md) &nbsp;·&nbsp; [Credits](CREDITS.md) &nbsp;·&nbsp; [MIT license](LICENSE)

<sub>Shagred (শাগরেদ) is Bangla for "apprentice". This is your apprentice's exam.</sub>

</div>

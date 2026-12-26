<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo-light.svg" alt="Shagred" width="420">
  </picture>
</h1>

[![Tests](https://github.com/sohan-es/shagred/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/sohan-es/shagred/actions/workflows/test.yml)

**Test if your AI understands how people really type.**

Your AI understands "Where is my order?". Does it understand `amr oder kothai vai`?

Many people write Bangla in English letters (Banglish), with short forms and spelling mistakes. Shagred rewrites your test questions that way, asks your AI, and shows what it got wrong.

*Shagred (শাগরেদ) is Bangla for "apprentice". This is your apprentice's exam.*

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

## Help

Shagred is new and only knows Banglish for now. The best help is **how you really type**: [send a spelling](https://github.com/sohan-es/shagred/issues/new/choose) or read [how to help](CONTRIBUTING.md). Please never add real customers' messages.

Found a security problem? [Report it privately](SECURITY.md).

## License

[MIT](LICENSE). Spellings counted in [BanglaTLit](https://huggingface.co/datasets/aplycaebous/BanglaTLit) and [four more collections](CREDITS.md).

<br>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/cave-dark.svg">
    <img src="assets/cave-light.svg" alt="Shagred" width="760">
  </picture>
</p>

<h3 align="center">Shagred</h3>

<p align="center">Test if your AI understands how people really type.</p>

<br>

Many people write Bangla in English letters, with short forms and spelling mistakes. Shagred rewrites your test questions that way, asks your AI, and shows what it got wrong.

## Install

```bash
pip install git+https://github.com/sohan-es/shagred
shagred demo
```

You need Python 3.11 or newer. The demo needs no AI and no key.

## Use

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

You get a report with a score for English and for each way of typing, and a list of every question your AI missed. The [guide](docs/guide.md) shows how to connect your AI and how the scoring works.

> [!WARNING]
> Shagred sends real questions such as "cancel my order". Use a test copy of your AI.

## Contributing

Shagred is new and only knows Banglish for now. The best help is **how you really type**: fix a spelling in [`banglish.py`](src/shagred/banglish.py) or open an issue. Please never add real customers' messages.

## License

[MIT](LICENSE). Spellings counted in [BanglaTLit](https://huggingface.co/datasets/aplycaebous/BanglaTLit).

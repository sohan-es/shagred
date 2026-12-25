<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo-light.svg" alt="Shagred" width="380">
  </picture>
</p>

<p align="center"><b>Test if your AI understands how people really type.</b></p>

<p align="center">
  <a href="#try-it">Try it</a> &nbsp;·&nbsp;
  <a href="#test-your-own-ai">Test your own AI</a> &nbsp;·&nbsp;
  <a href="docs/guide.md">Guide</a> &nbsp;·&nbsp;
  <a href="#help-make-it-better">Help</a>
</p>

<br>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/idea-dark.svg">
    <img src="assets/idea-light.svg" alt="One neat Banglish line, typed in five ways. The demo agent understood two of them." width="840">
  </picture>
</p>

<br>

Many people write Bangla in English letters, with short forms and spelling mistakes. Your AI may pass every test in English and still not understand them.

Shagred takes your test questions, rewrites them the way people type, asks your AI, and shows what it got wrong. No AI writes the questions, and the spellings were counted in 29,393 real posts.

## Try it

You need Python 3.11 or newer. The demo needs no AI and no key.

```bash
pip install git+https://github.com/sohan-es/shagred
shagred demo
```

It tests a small pretend food app that only looks for words it knows. This is how that app scores:

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/scores-dark.svg">
    <img src="assets/scores-light.svg" alt="Demo scores for each way of typing. English and neat Banglish get 100%, short chat style gets the lowest score." width="840">
  </picture>
</p>

<sub>An example of a result, not a score of any real AI.</sub>

## Test your own AI

**1. Make a test file**

```bash
shagred init shagred.toml
```

**2. Write your questions**, and what your AI should do for each one

```toml
[agent]
url = "http://localhost:8000/chat"

[[case]]
id = "order-status"
english = "Where is my order 4512?"
banglish = "amar order 4512 kothay?"
expect = { tool = "order_status", args = { order_id = "4512" } }
```

**3. Run it**

```bash
shagred run shagred.toml
```

You get a report page, all results as JSON, and a file with only the failed questions, ready for fixing your AI.

Your AI needs one web address that Shagred can ask. The [guide](docs/guide.md#connect-your-ai) shows the format.

> [!WARNING]
> Shagred sends real questions such as "cancel my order". Use a test copy of your AI, never one that can change real orders or money.

## Why trust the score

- **Real spellings.** Common ones come often and rare ones come rarely, as in real posts.
- **Fair.** English and every way of typing are asked the same number of times.
- **Honest.** It shows how sure the score is, and says when a gap could still be luck.
- **Repeatable.** The same seed gives the same questions, so you can compare two versions of your AI.

[How the scoring works](docs/guide.md#how-it-scores) · [What it can't do yet](docs/guide.md#limits)

## Help make it better

Shagred is new, and only knows Banglish for now. The most useful help is **how you really type**. If a word is missing or looks wrong, change the `GUESSED` list in [`banglish.py`](src/shagred/banglish.py) or open an issue. Please never add real customers' messages, names or phone numbers.

## Thanks

The spellings were counted in [BanglaTLit](https://huggingface.co/datasets/aplycaebous/BanglaTLit) (MIT). For testing across full languages, see [LangDrift](https://github.com/RubenGlez/langdrift). For general AI testing, see [promptfoo](https://github.com/promptfoo/promptfoo).

*Shagred (শাগরেদ) is Bangla for "apprentice". This is your apprentice's exam.*

[MIT License](LICENSE)

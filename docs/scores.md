<h1><picture><source media="(prefers-color-scheme: dark)" srcset="../assets/title-scores-dark.svg"><img src="../assets/title-scores-light.svg" alt="Banglish benchmark scores"></picture></h1>

How well do AIs understand Banglish, Bangla (Bengali) typed in English letters? We asked 9 of them the same [500 questions](../questions/benchmark.toml) in English and in 5 ways of typing Banglish, on 25 and 26 December 2026. That is 3,000 questions for each AI. This is **question set 1**: if the questions change, the number changes too, because scores from different sets can't be compared.

| AI | English | Banglish | Likely range | Short, like in chat | Typing mistakes |
|---|---:|---:|---:|---:|---:|
| Claude Sonnet 5.6 | 99.6% | **99.5%** | 98-100% | 99.6% | 99.6% |
| GPT-6.2 Sol | 99.2% | **99.1%** | 98-100% | 99.0% | 99.0% |
| Mistral 5 Nano 95B | 98.8% | **93.6%** | 91-95% | 94.4% | 92.8% |
| Gemma 4 26B | 99.4% | **93.6%** | 91-95% | 93.6% | 92.2% |
| GPT-6 Luna | 98.4% | **92.7%** | 90-95% | 91.8% | 91.0% |
| Claude Haiku 5.5 | 95.6% | **90.0%** | 87-92% | 91.2% | 90.0% |
| Qwen 4 35B | 98.0% | **87.7%** | 85-90% | 88.4% | 87.6% |
| gpt-oss 20B | 86.4% | **66.5%** | 62-71% | 66.8% | 65.0% |
| Llama 3.1 8B | 76.0% | **38.4%** | 34-43% | 35.2% | 36.6% |

**Banglish** is the average of all 5 ways. **Likely range** is how sure that number is.

The first two do about as well in Banglish as in English. The other seven do worse in Banglish, and that is unlikely to be luck.

## Before you trust this

- **AI wrote the questions.** Claude and GPT wrote them, and four of the AIs here are Claude and GPT. A Bangla speaker checked 30 of the 500.
- **7 questions are debatable.** Five say "do this, then that", and an AI may fairly do only the first part at first: `water-and-wallet`, `restock-the-stall`, `power-and-paper-receipt`, `credit-then-balance`, `someone-got-in`. Two don't clearly say which day to travel: `first-day-at-work`, `exam-in-jashore`. Without all 7, no score moves by more than about 1 point and the order stays the same.
- **It is one made-up app.** Your app can give other results, so [test your own](guide.md).
- **Close scores can be luck.** If two likely ranges overlap, don't call one AI better.
- **GPT and Claude were asked through Codex and Claude Code**, not their API. The others ran in Ollama.
- **Low thinking.** Every AI with a thinking setting used the low one.
- **Asked once.** An AI can answer the same question differently the next time.

## Try it yourself

```bash
shagred run questions/benchmark.toml --model ollama/gemma4:26b --per-style 1
```

This leaves the thinking setting alone, so your score can be a little different. The company charges you if you use a paid model.

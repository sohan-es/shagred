# Credits

Shagred's own code is under the [MIT license](LICENSE).

The word list in [`spellings.json`](src/shagred/spellings.json) was counted from five open collections of real posts. Thank you to the people who made them.

| Collection | Authors | Licence |
|---|---|---|
| [BanglaTLit](https://huggingface.co/datasets/aplycaebous/BanglaTLit) | Fahim et al. | MIT |
| [BnSentMix](https://huggingface.co/datasets/aplycaebous/BnSentMix) | Alam et al. | MIT |
| [EComReviews-BD](https://data.mendeley.com/datasets/77dpfy4h9p/1) | Haque et al. | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [Bangla and Banglish E-Commerce Reviews](https://data.mendeley.com/datasets/n4n5y34p3s/1) | Shakil and Talukder | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [Multilabel Sentiment and Emotion Dataset](https://data.mendeley.com/datasets/rzjfg7t9kf/1) | Rashid et al. | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

**What we changed:** we grouped spellings of the same word and counted them. Shagred has only the words and the counts, never a post. [`build_spellings.py`](tools/build_spellings.py) shows how.

The authors of these collections do not endorse Shagred.

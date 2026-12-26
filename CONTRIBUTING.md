# Help Shagred

The best help is **how you really type**. No code needed.

| You have | Do this |
|---|---|
| **A spelling** | [Send it](https://github.com/sohan-es/shagred/issues/new?template=spelling.yml) |
| **A bug** | [Report it](https://github.com/sohan-es/shagred/issues/new?template=bug.yml) |
| **A big idea** | [Tell us first](https://github.com/sohan-es/shagred/issues/new) |
| **A security problem** | [Report it privately](SECURITY.md) |
| **Code** | Run the tests, then open a pull request |

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

New spellings go in `GUESSED` in [`banglish.py`](src/shagred/banglish.py). A bug fix needs a test.

> [!IMPORTANT]
> Never send real customers' messages, names or phone numbers.

Your work will be under the [MIT license](LICENSE).

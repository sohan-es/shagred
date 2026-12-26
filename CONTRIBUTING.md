<h1><picture><source media="(prefers-color-scheme: dark)" srcset="assets/title-help-dark.svg"><img src="assets/title-help-light.svg" alt="Help Shagred"></picture></h1>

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

## A new version

1. Write what changed at the top of [`CHANGELOG.md`](CHANGELOG.md).
2. Change the number in [`__init__.py`](src/shagred/__init__.py): `0.3.0` to `0.3.1` for a fix, to `0.4.0` for something new.

GitHub tests it, makes the release and sends it to PyPI.

> [!IMPORTANT]
> Never send real customers' messages, names or phone numbers.

Your work will be under the [MIT license](LICENSE).

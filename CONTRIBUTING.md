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

## A new version

1. Write what changed at the top of [`CHANGELOG.md`](CHANGELOG.md).
2. Change the number in [`__init__.py`](src/shagred/__init__.py): `0.2.0` to `0.2.1` for a fix, to `0.3.0` for something new. Write the same number in [`plugin.json`](.claude-plugin/plugin.json).

GitHub tests it and makes the release.

> [!IMPORTANT]
> Never send real customers' messages, names or phone numbers.

Your work will be under the [MIT license](LICENSE).

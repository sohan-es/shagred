# Help Shagred

The best help is **how you really type**. You do not need to write code.

## Send a spelling

[Open an issue](https://github.com/sohan-es/shagred/issues/new/choose) with the word and the ways you type it.

Please never send real customers' messages, names or phone numbers. Write your own example.

## Change the code

```bash
git clone https://github.com/sohan-es/shagred
cd shagred
PYTHONPATH=src python3 -m unittest discover -s tests
```

- **Spellings:** add them to `GUESSED` in [`banglish.py`](src/shagred/banglish.py). Do not edit `spellings.json` by hand, because it is counted from real posts.
- **Bugs:** add a test that fails without your fix.
- **Bigger ideas:** open an issue first, so no work is wasted.

Then open a pull request. The tests run on it by themselves.

Your work will be under the [MIT license](LICENSE), like the rest of Shagred. Found a security problem? See [SECURITY.md](SECURITY.md).

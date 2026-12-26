"""Keeps every answer the moment it arrives, so a test that stopped can go on without asking (and paying) twice."""

from __future__ import annotations

import json
from pathlib import Path

from .core import ConfigError, Result


class Saved:
    """The answers of an unfinished test, in unfinished.jsonl: first a line about the test, then one line for each answer."""

    def __init__(self, folder: str | Path, about: dict, resume: bool = False):
        self.path, self.about, self._file = Path(folder) / "unfinished.jsonl", about, None
        old, answers = self._read()
        self.waiting = 0 if resume else len(answers)  # answers of an earlier test, which a new one will replace
        self.done = answers if resume else []
        self.count = len(self.done)
        if resume and not answers:
            raise ConfigError(f"Nothing to go on with: there is no unfinished test in {folder}")
        if resume and old != about:
            raise ConfigError(f"The unfinished test in {folder} is another one: {old.get('agent')} with {old.get('file')}")

    def _read(self) -> tuple[dict, list[dict]]:
        lines = []
        try:
            for line in self.path.read_text(encoding="utf-8").splitlines():
                lines.append(json.loads(line))
        except (FileNotFoundError, ValueError):
            pass  # the last line is cut off when the computer stopped while writing it
        return (lines[0], lines[1:]) if lines else ({}, [])

    def _write(self, line: dict) -> None:
        self._file.write(json.dumps(line, ensure_ascii=False, default=str) + "\n")
        self._file.flush()

    def add(self, result: Result) -> None:
        if result.status == "error":
            return  # it is asked again
        if not self._file:  # only now, so a test that can't start replaces nothing
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._file = self.path.open("w", encoding="utf-8")
            for line in (self.about, *self.done):
                self._write(line)
        self.count += 1
        self._write({"case": result.case, "style": result.style, "question": result.question, "got": result.got, "reply": result.reply})

    def close(self, finished: bool) -> None:
        if self._file:
            self._file.close()
        if finished:  # results.json has everything now
            self.path.unlink(missing_ok=True)

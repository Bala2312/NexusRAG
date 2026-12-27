"""Paces a finished answer so it appears the way someone would say it.

The robot in ui/robot moves its mouth while words are arriving and closes it in
the pauses, so this timing is what makes it look like it is talking.
"""
import re
import time
from html import escape

import streamlit as st

WORD = 0.055
PAUSE = 0.26
LONGEST = 14.0  # seconds; long answers are sped up to fit


def _pause_after(word: str) -> float:
    if re.search(r"[.!?:]['\")*]*\s*$", word) or "\n" in word:
        return PAUSE
    return PAUSE / 2 if re.search(r"[,;]\s*$", word) else 0.0


def speak(text: str):
    """Yield the answer word by word, resting at punctuation."""
    words = re.findall(r"\s*\S+\s*", text)
    waits = [WORD + _pause_after(word) for word in words]
    scale = min(1.0, LONGEST / (sum(waits) or 1))
    for word, wait in zip(words, waits):
        yield word
        time.sleep(wait * scale)


def spoken(text: str) -> str:
    """The answer without Markdown, for the browser's voice."""
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"^\s*(?:[-*+]|#{1,6}|>|\|)\s*", "", text, flags=re.M)
    return re.sub(r"[*_`|#]+", "", text).strip()


def cue(slot, state: str, turn: str, say: str = "") -> None:
    """Tell the robot what the chat is doing. It reads this element from the page."""
    slot.html(f'<span class="px-cue" data-state="{state}" data-turn="{escape(turn)}" data-say="{escape(spoken(say))}"></span>')

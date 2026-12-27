"""Paces an answer so it appears the way someone would say it.

The robot in ui/robot moves its mouth while words are arriving and closes it in
the pauses, so this timing is what makes it look like it is talking.
"""
import re
import time
from html import escape

import streamlit as st

# Seconds
WORD = 0.04
PAUSE = 0.22
MAX_LAG = 1.5  # speeds up when more than this is waiting to be shown
TICK = 0.03
CUE_TIME = 0.2


def _pause_after(word: str) -> float:
    if re.search(r"[.!?:]['\")*]*\s*$", word) or "\n" in word:
        return PAUSE
    return PAUSE / 2 if re.search(r"[,;]\s*$", word) else 0.0


def speak(live, on_complete):
    """Yield a LiveAnswer's words as they arrive, resting at punctuation.

    Calls `on_complete` with the full text as soon as the model has finished it,
    which is usually a little before the last words are shown.
    """
    shown = 0
    completed = None
    while True:
        done = live.done  # read before the text, so that nothing written last is missed
        if live.error:
            return
        if done and completed is None:
            on_complete(live.text)
            completed = time.monotonic()
        words = re.findall(r"\s*\S+\s*", live.text[shown:])
        if not done:
            words = words[:-1]  # the last one may be half written
        if not words:
            if done:
                break
            time.sleep(TICK)
            continue
        waits = [WORD + _pause_after(word) for word in words]
        scale = min(1.0, MAX_LAG / sum(waits))
        piece, wait = "", 0.0
        for word, pause in zip(words, waits):
            piece += word
            wait += pause * scale
            if wait >= TICK:
                break
        shown += len(piece)
        yield piece
        time.sleep(wait)
    # Leave the finished cue up long enough for the robot to read it
    time.sleep(max(0.0, CUE_TIME - (time.monotonic() - completed)))


def spoken(text: str) -> str:
    """The answer without Markdown, for the browser's voice."""
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"^\s*(?:[-*+]|#{1,6}|>|\|)\s*", "", text, flags=re.M)
    return re.sub(r"[*_`|#]+", "", text).strip()


def cue(slot, state: str, turn: str, say: str = "") -> None:
    """Tell the robot what the chat is doing. It reads this element from the page."""
    slot.html(f'<span class="px-cue" data-state="{state}" data-turn="{escape(turn)}" data-say="{escape(spoken(say))}"></span>')

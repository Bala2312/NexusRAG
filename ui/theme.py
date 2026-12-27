"""Loads the app's stylesheet and icons. Colours and sizes come from the Figma file."""
import base64
from functools import lru_cache
from pathlib import Path

import streamlit as st

_HERE = Path(__file__).parent


@lru_cache
def _stylesheet() -> str:
    """theme.css plus one `--icon-<name>` variable per file in ui/icons."""
    icons = "".join(
        f"--icon-{path.stem}:url(data:image/svg+xml;base64,{base64.b64encode(path.read_bytes()).decode()});"
        for path in sorted((_HERE / "icons").glob("*.svg"))
    )
    return f"<style>:root{{{icons}}}\n{(_HERE / 'theme.css').read_text(encoding='utf-8')}</style>"


def inject_theme() -> None:
    st.html(_stylesheet())


def icon(name: str) -> str:
    return f'<i class="px-icon" style="--i:var(--icon-{name})"></i>'

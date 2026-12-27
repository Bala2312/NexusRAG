"""The talking robot at the top of the chat."""
from pathlib import Path

import streamlit as st

from ui import APP_NAME

_HERE = Path(__file__).parent


def _read(name: str) -> str:
    return (_HERE / name).read_text(encoding="utf-8")


_robot = st.components.v2.component(
    "parallax_robot", html=_read("robot.html"), css=_read("robot.css"), js=_read("robot.js")
)


def render_robot(title: str | None = None) -> None:
    """Show the robot: full size on a new chat, or a compact strip when `title` is set."""
    _robot(data={"name": APP_NAME, "title": title}, key="robot", height="content")

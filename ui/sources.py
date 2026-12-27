"""Turns the documents behind an answer into numbered citations, and draws them."""
import os
from html import escape
from urllib.parse import urlparse

import streamlit as st

from ui.theme import icon

SNIPPET_LENGTH = 420
CHIPS = 4


def _plural(count: int, noun: str) -> str:
    return f"{count} {noun}" + ("" if count == 1 else "s")


def group_sources(docs) -> list[dict]:
    """One entry per distinct file or page, in the order they were retrieved."""
    grouped: dict[str, dict] = {}
    for doc in docs or []:
        raw = str(doc.metadata.get("source", "Unknown document"))
        web = raw.startswith(("http://", "https://"))
        if raw not in grouped:
            host = urlparse(raw).netloc.removeprefix("www.") if web else ""
            name = (doc.metadata.get("title") or host) if web else os.path.basename(raw)
            grouped[raw] = {"name": str(name), "url": raw if web else None, "host": host, "pages": set(), "text": doc.page_content.strip()}
        page = doc.metadata.get("page")
        if isinstance(page, (int, float)):
            grouped[raw]["pages"].add(int(page) + 1)
    return list(grouped.values())


def _detail(source: dict) -> str:
    if source["url"]:
        return f"Web · {source['host']}"
    pages = sorted(source["pages"])
    if not pages:
        return "Document"
    return f"Document · {'p.' if len(pages) == 1 else 'pp.'} {', '.join(map(str, pages[:4]))}"


def summary(sources: list[dict]) -> str:
    """For example: Based on 2 documents and 1 web source."""
    web = sum(1 for s in sources if s["url"])
    docs = len(sources) - web
    parts = [_plural(docs, "document")] if docs else []
    if web:
        parts.append(_plural(web, "web source"))
    return f"Based on {' and '.join(parts)}" if parts else "No sources found for this answer"


def render_chips(sources: list[dict]) -> None:
    """The row under an answer: its first few sources, and a copy button."""
    chips = []
    for number, source in enumerate(sources[:CHIPS], 1):
        label = f'<span>{number} · {escape(source["name"])}</span>'
        if source["url"]:
            chips.append(f'<a class="px-chip web" href="{escape(source["url"])}" target="_blank" rel="noopener">{icon("link")}{label}</a>')
        else:
            chips.append(f'<span class="px-chip">{icon("file")}{label}</span>')
    if len(sources) > CHIPS:
        chips.append(f'<span class="px-more">and {len(sources) - CHIPS} more</span>')
    st.html(
        f'<div class="px-chips">{"".join(chips)}</div>'
        f'<button type="button" class="px-copy" aria-label="Copy answer">{icon("copy")}</button>'
    )


def render_citations(sources: list[dict]) -> None:
    """The Sources panel's list. Files open to show the passage; web pages link out."""
    if not sources:
        st.html(
            '<p class="px-label">CITATIONS</p>'
            f'<div class="px-row">{icon("link")}<p>Check the documents and pages behind each answer here.</p></div>'
        )
        return
    rows = []
    for number, source in enumerate(sources, 1):
        text = f'<b>{number:02}</b><div><strong>{escape(source["name"])}</strong><small>{escape(_detail(source))}</small></div>'
        if source["url"]:
            rows.append(f'<a class="px-cite web" href="{escape(source["url"])}" target="_blank" rel="noopener">{text}{icon("link")}</a>')
        else:
            snippet = source["text"][:SNIPPET_LENGTH] + ("…" if len(source["text"]) > SNIPPET_LENGTH else "")
            rows.append(f'<details class="px-cite"><summary>{text}{icon("chev")}</summary><p>{escape(snippet)}</p></details>')
    st.html(f'<p class="px-label">CITATIONS IN THIS ANSWER</p>{"".join(rows)}')

import os
import tempfile
import threading
import time
import uuid
from html import escape

import streamlit as st

from chatbot.config import TOP_K
from ui import APP_NAME
from ui.live import LiveAnswer
from ui.robot import render_robot
from ui.sources import render_chips, render_citations, summary
from ui.speech import cue, speak
from ui.theme import icon, inject_theme

FILE_TYPES = ["txt", "pdf", "docx"]
EXAMPLE = "What is LangChain, and what are its two main ideas?"
SCOPES = {(True, True): "Docs + Web", (True, False): "Docs only", (False, True): "Web only"}

st.set_page_config(page_title=APP_NAME, page_icon="🤖", layout="wide", initial_sidebar_state=232)
state = st.session_state


# --- State ---------------------------------------------------------------

def new_chat():
    """Start an empty chat. It is only listed once it has a question in it."""
    state.chats = [c for c in state.get("chats", []) if c["messages"]]
    state.chats.insert(0, {"id": str(uuid.uuid4()), "title": None, "messages": []})
    state.current = state.chats[0]["id"]


def open_chat(chat_id):
    state.current = chat_id


def ask(question):
    chat = current_chat()
    chat["title"] = chat["title"] or question
    chat.pop("live", None)  # left over only if the last answer was stopped
    chat["messages"].append({"role": "user", "content": question})


def current_chat():
    return next(c for c in state.chats if c["id"] == state.current)


def set_scope(source, widget):
    """Turn documents or web search on or off. One of them always stays on."""
    state.scope[source] = state[widget]
    if not any(state.scope.values()):
        state.scope["web" if source == "docs" else "docs"] = True


if "chats" not in state:
    new_chat()
state.setdefault("scope", {"docs": True, "web": True})
state.setdefault("files", [])
state.setdefault("problems", [])
state.setdefault("pipelines", {})
state.setdefault("panel_open", True)
state.setdefault("upload_round", 0)


# --- Backend -------------------------------------------------------------

@st.cache_resource(show_spinner=False)
def warm_up():
    """Load the embedding model once per server, while the first visitor is still typing."""
    def load():
        from chatbot.embeddings import embeddings
        import chatbot.rag  # noqa: F401

        embeddings.embed_query("warm up")

    thread = threading.Thread(target=load, daemon=True)
    thread.start()
    return thread


def get_pipeline():
    """The RAG pipeline for the chosen sources, built on first use."""
    scope = (state.scope["docs"], state.scope["web"])
    if scope not in state.pipelines:
        warm_up().join()
        # Imported here so the page shows before the embedding model loads
        from langchain_core.retrievers import BaseRetriever
        from chatbot.rag import RAGPipeline
        from chatbot.retriever import create_retriever

        class NoResults(BaseRetriever):
            def _get_relevant_documents(self, query, *, run_manager):
                return []

        retriever, latency = create_retriever(TOP_K)
        print(f"Retriever initialization latency: {latency:.4f} seconds")
        if not scope[0]:
            retriever.local_retriever = NoResults()
        if not scope[1]:
            retriever.web_retriever = NoResults()
        state.pipelines[scope] = RAGPipeline(retriever)
    return state.pipelines[scope]


def index_files(files):
    """Add files to the knowledge base. Failures are kept in state.problems."""
    from chatbot.vectorstore import index_file_to_typesense

    state.problems = []
    for file in files:
        path = None
        with st.spinner(f"Adding {file.name}"):
            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.name)[1].lower()) as temp:
                    temp.write(file.getvalue())
                    path = temp.name
                index_file_to_typesense(path, real_filename=file.name)
                if file.name not in state.files:
                    state.files.append(file.name)
            except Exception as e:
                state.problems.append(f"{file.name} wasn't added: {e}")
            finally:
                if path:
                    os.remove(path)
    # Rebuild so the next question sees the new files
    state.pipelines.clear()


def show_problems():
    for problem in state.problems:
        st.error(problem)


# --- Pieces --------------------------------------------------------------

def uploader(place):
    files = st.file_uploader(
        "Upload documents", type=FILE_TYPES, accept_multiple_files=True,
        key=f"upload_{place}_{state.upload_round}", label_visibility="collapsed",
    )
    if files:
        index_files(files)
        state.upload_round += 1  # a new key empties the uploader
        st.rerun(scope="fragment" if place == "library" else "app")


def file_list():
    for name in state.files:
        kind = os.path.splitext(name)[1].lstrip(".").upper()
        st.html(
            f'<div class="px-file"><span class="px-tile">{icon("file")}</span>'
            f"<div><strong>{escape(name)}</strong><small>{kind} · Indexed</small></div></div>"
        )


def scope_toggle(source, place):
    name, about, glyph = {
        "docs": ("Documents", "Search uploaded files", "file"),
        "web": ("Web search", "Find current public sources", "world"),
    }[source]
    key = f"scope_{source}_{place}"
    state[key] = state.scope[source]
    with st.container(key=f"px_scope_{source}_{place}", horizontal=True, vertical_alignment="center"):
        st.html(f'<div class="px-source {source}">{icon(glyph)}<div><strong>{name}</strong><small>{about}</small></div></div>')
        st.toggle(name, key=key, label_visibility="collapsed", on_change=set_scope, args=(source, key))


@st.dialog("Knowledge library")
def library():
    st.caption(f"Files you add here are used to answer your questions. {APP_NAME} also keeps files added earlier.")
    uploader("library")
    show_problems()
    file_list()


def sidebar():
    with st.sidebar:
        st.html(
            f'<div class="px-brand"><span>{icon("brand")}</span>'
            f"<div><strong>{APP_NAME}</strong><small>RESEARCH ASSISTANT</small></div></div>"
        )
        with st.container(key="px_nav"):
            st.button("New chat", key="nav_new", on_click=new_chat, width="stretch")
            if st.button("Knowledge library", key="nav_library", width="stretch"):
                library()
        past = [c for c in state.chats if c["messages"]]
        if past:
            with st.container(key="px_recent"):
                st.html('<p class="px-label">RECENT CHATS</p>')
                for c in past:
                    here = c["id"] == state.current
                    st.button(
                        c["title"], key=f"chat_{'here_' if here else ''}{c['id']}",
                        on_click=open_chat, args=(c["id"],), width="stretch",
                    )


def header(chat):
    with st.container(key="px_header", horizontal=True, vertical_alignment="center"):
        st.html(
            f'<div class="px-crumbs">{icon("chat")}<span>Chats</span>{icon("chev")}'
            f'<strong>{escape(chat["title"] or "New chat")}</strong></div>'
        )
        st.html(f'<div class="px-grounded">{icon("spark")}Grounded mode</div>', width="content")
        if st.button("Hide sources" if state.panel_open else "Show sources", key="toggle_panel"):
            state.panel_open = not state.panel_open
            st.rerun()


def sources_panel(chat):
    with st.container(key="px_panel"):
        st.html(
            '<div class="px-heading"><p class="px-label">RETRIEVAL</p><h2>Sources</h2>'
            f"<p>Choose what {APP_NAME} can use to answer your questions.</p></div>"
        )
        with st.container(key="px_scopes"):
            scope_toggle("docs", "panel")
            scope_toggle("web", "panel")
        with st.container(key="px_files"):
            count = f"<span>{len(state.files):02}</span>" if state.files else ""
            st.html(f'<p class="px-label">DOCUMENTS{count}</p>')
            uploader("panel")
            file_list()
        with st.container(key="px_citations"):
            answers = [m for m in chat["messages"] if m["role"] == "assistant"]
            render_citations(answers[-1].get("sources", []) if answers else [])
        st.html(f'<p class="px-note">{icon("spark")}Sources are linked when available.</p>')


def composer():
    with st.bottom:
        with st.container(key="px_composer"):
            with st.container(key="px_box"):
                sent = st.chat_input(
                    "Ask a question about your documents or the web…",
                    accept_file="multiple", file_type=FILE_TYPES, submit_mode="disable",
                )
                with st.popover(SCOPES[state.scope["docs"], state.scope["web"]], key="scope_menu"):
                    scope_toggle("docs", "menu")
                    scope_toggle("web", "menu")
            st.html(f'<p class="px-disclaimer">{APP_NAME} can make mistakes. Check important claims against their sources.</p>')
    return sent


def answer_header(note, count=0):
    badge = f"<em>{count} SOURCE{'' if count == 1 else 'S'}</em>" if count else ""
    st.html(
        f'<div class="px-who"><span>{icon("brand")}</span>'
        f"<div><strong>{APP_NAME}</strong><small>{note}</small></div>{badge}</div>"
    )


def message(chat, index, item):
    if item["role"] == "user":
        with st.container(key=f"px_user_{chat['id']}_{index}"):
            st.html('<p class="px-you">YOU</p>')
            st.markdown(item["content"])
        return
    with st.container(key=f"px_answer_{chat['id']}_{index}"):
        if "error" in item:
            answer_header("No answer yet")
            st.error(f"The answer didn't come through: {item['error']}")
            return
        answer_header(summary(item["sources"]), len(item["sources"]))
        st.markdown(item["content"])
        render_chips(item["sources"])


def reply(chat):
    """Answer the last question: the robot searches, then talks as the words arrive."""
    index = len(chat["messages"])
    turn = f"{chat['id']}-{index}"
    slot = st.empty()
    cue(slot, "thinking", turn)
    with st.container(key=f"px_answer_{chat['id']}_{index}"):
        head = st.empty()
        with head.container():
            answer_header("Looking for sources")
        with st.container(key="px_live"):
            body = st.empty()
            body.html('<div class="px-wait"><i></i><i></i><i></i></div>')
            try:
                # Already there if the page was rerun while the answer was being written
                if "live" not in chat:
                    question = chat["messages"][-1]["content"]
                    chat["live"] = LiveAnswer(get_pipeline().stream(question, session_id=chat["id"]))
            except Exception as e:
                chat["messages"].append({"role": "assistant", "error": str(e)})
                st.rerun()
            live = chat["live"]
            while live.sources is None and not live.done:
                time.sleep(0.02)
            if live.sources is not None:
                with head.container():
                    answer_header(summary(live.sources), len(live.sources))
            while not live.text and not live.done:
                time.sleep(0.02)
            if not live.error:
                cue(slot, "talking", turn)
                body.write_stream(speak(live, lambda text: cue(slot, "talking", turn, text)))
    if live.error:
        chat["messages"].append({"role": "assistant", "error": live.error})
    else:
        chat["messages"].append({"role": "assistant", "content": live.text, "sources": live.sources or []})
    del chat["live"]
    st.rerun()


# --- Page ----------------------------------------------------------------

inject_theme()
warm_up()
sent = composer()
question = sent.text.strip() if sent and sent.text else ""
files = sent.files if sent else []
if sent:
    state.problems = []
if question and not files:
    ask(question)

chat = current_chat()
messages = chat["messages"]

sidebar()
header(chat)
with st.container(key="px_stage"):
    render_robot(chat["title"])

# Fixed slots, so nothing below shifts position when these come and go
example_slot, panel_slot = st.empty(), st.empty()
if not messages:
    with example_slot.container(key="px_try", horizontal=True, vertical_alignment="center"):
        st.html(f'<div class="px-example"><em>TRY IT</em><span>{EXAMPLE}</span></div>')
        st.button("Run example", key="run_example", on_click=ask, args=(EXAMPLE,))
if state.panel_open:
    with panel_slot.container():
        sources_panel(chat)

with st.container(key="px_adding"):
    if files:
        index_files(files)
        if question:
            ask(question)
        st.rerun()
    show_problems()

with st.container(key="px_messages"):
    for i, item in enumerate(messages):
        message(chat, i, item)
    if messages and "error" in messages[-1]:
        cue(st, "error", f"{chat['id']}-{len(messages) - 1}")
    if messages and messages[-1]["role"] == "user":
        reply(chat)

"""An answer that is still being written.

The model runs on its own thread, so a click that makes Streamlit rerun the page
neither stops the answer nor asks the question twice.
"""
import threading

from ui.sources import group_sources


class LiveAnswer:
    def __init__(self, events):
        """`events` yields what RAGPipeline.stream does: the sources, then pieces of text."""
        self.text = ""
        self.sources = None  # None until the search has finished
        self.error = None
        self.done = False
        threading.Thread(target=self._run, args=(events,), daemon=True).start()

    def _run(self, events):
        try:
            for event in events:
                if "sources" in event:
                    self.sources = group_sources(event["sources"])
                else:
                    self.text += event["answer"]
        except Exception as e:
            self.error = str(e) or type(e).__name__
        finally:
            self.done = True

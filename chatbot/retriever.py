import os
import time
from typing import List

from langchain_core.retrievers import BaseRetriever
from langchain_core.documents import Document
from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_community.retrievers import TavilySearchAPIRetriever

from chatbot.config import TOP_K, TAVILY_API_KEY
from chatbot.vectorstore import get_local_retriever

if TAVILY_API_KEY:
    os.environ["TAVILY_API_KEY"] = TAVILY_API_KEY
TAVILY_MAX_QUERY_LENGTH = 380


class HybridRetriever(BaseRetriever):

    local_retriever: BaseRetriever
    web_retriever: BaseRetriever

    def _get_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun
    ) -> List[Document]:

        #
        try:
            local_docs = self.local_retriever.invoke(query)
        except Exception as e:
            print(f"[HybridRetriever] Local retrieval failed: {e}")
            local_docs = []

        
        safe_query = str(query).strip()[:TAVILY_MAX_QUERY_LENGTH]
        try:
            web_docs = self.web_retriever.invoke(safe_query)
        except Exception as e:
            print(f"[HybridRetriever] Web retrieval failed: {e}")
            web_docs = []

        
        return local_docs + web_docs


def create_retriever(top_k: int = TOP_K, source_filter : str = None):

    start_time = time.time()

    local_retriever = get_local_retriever(top_k,source_filter = source_filter)
    web_retriever = TavilySearchAPIRetriever(
        k=top_k,
        search_depth="advanced",
    )

    retriever = HybridRetriever(
        local_retriever=local_retriever,
        web_retriever=web_retriever,
    )

    latency = time.time() - start_time
    return retriever, latency

import os
from chatbot.config import TOP_K, TAVILY_API_KEY
from langchain_community.retrievers import TavilySearchAPIRetriever

# Set the environment variable for Tavily API authentication
os.environ["TAVILY_API_KEY"] = TAVILY_API_KEY

def create_retriever(TOP_K):
    
    #  Live Web Search Retriever configured to fetch Top-K results
    web_retriever = TavilySearchAPIRetriever(
        k=TOP_K,
        search_depth="advanced" # optimized context scraping
    )
    
    return web_retriever
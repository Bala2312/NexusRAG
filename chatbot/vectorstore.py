
import hashlib
import os
from langchain_community.document_loaders import TextLoader, PyPDFium2Loader, Docx2txtLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Typesense


from chatbot.embeddings import embeddings
from chatbot.config import (
    DOCUMENT_PATH,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    TYPESENSE_CONFIG,
)

import typesense

def _get_typesense_client():
    return typesense.Client({
        "api_key": TYPESENSE_CONFIG["api_key"],
        "nodes": [{
            "host": TYPESENSE_CONFIG["host"],
            "port": TYPESENSE_CONFIG["port"],
            "protocol": TYPESENSE_CONFIG["protocol"],
        }],
        "connection_timeout_seconds": 60,
    })

def get_local_retriever(top_k: int = None, source_filter : str = None):
    vectorstore = Typesense(
        typesense_client=_get_typesense_client(),
        embedding=embeddings,
        typesense_collection_name=TYPESENSE_CONFIG["collection_name"],
    )
    search_kwargs = {"k": top_k} if top_k else {}

    if source_filter:
        search_kwargs["filter"] = f"metadata.source:={source_filter}"

    return vectorstore.as_retriever(search_kwargs=search_kwargs)

def get_raw_docs(file_path=None, real_filename = None):

    target_path = file_path if file_path else DOCUMENT_PATH
    file_extension = os.path.splitext(target_path)[1].lower()
    source_filename = real_filename if real_filename else os.path.basename(target_path)

    # format decider
    if file_extension == ".txt":
        loader = TextLoader(target_path, encoding="utf-8")
    elif file_extension == ".pdf":
        loader = PyPDFium2Loader(target_path)
    elif file_extension in [".docx", ".doc"]:
        loader = Docx2txtLoader(target_path)
    else:
        loader = TextLoader(target_path, encoding="utf-8")

    documents = loader.load()

    

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )

    docs = splitter.split_documents(documents)
    for doc in docs:
        doc.metadata["source"] = source_filename
    return docs

def create_vectorstore():
    
    docs = get_raw_docs()
    return index_docs_to_typesense(docs)

def index_file_to_typesense(file_path: str, real_filename: str = None):
    docs = get_raw_docs(file_path, real_filename = real_filename)
    return index_docs_to_typesense(docs)

def _chunk_ids(docs):
    """Ids built from the file's text, so uploading a file again replaces its chunks.

    The file name is left out on purpose: a renamed copy is still the same file,
    and different files that share a name must not overwrite each other.
    """
    digest = hashlib.sha256()
    for doc in docs:
        text = doc.page_content.encode("utf-8", "surrogatepass")
        digest.update(len(text).to_bytes(8, "big") + text)
    return [f"{digest.hexdigest()}-{i}" for i in range(len(docs))]

def index_docs_to_typesense(docs):
    """Store the chunks of one file."""
    vectorstore = Typesense.from_documents(
        docs,
        embeddings,
        ids=_chunk_ids(docs),
        typesense_client_params={
            "host": TYPESENSE_CONFIG["host"],
            "port": TYPESENSE_CONFIG["port"],
            "protocol": TYPESENSE_CONFIG["protocol"],
            "typesense_api_key": TYPESENSE_CONFIG["api_key"],
            "typesense_collection_name": TYPESENSE_CONFIG["collection_name"],
            "connection_timeout_seconds": 60
        },
    )
    return vectorstore
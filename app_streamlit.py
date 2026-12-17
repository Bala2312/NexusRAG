import streamlit as st
import uuid
import time
from chatbot.retriever import create_retriever
from chatbot.rag import RAGPipeline
from chatbot.config import TOP_K
import streamlit as st
import uuid
import tempfile
import os
from chatbot.vectorstore import index_file_to_typesense
from ui.theme import inject_theme, render_hero, section_label



st.set_page_config(page_title="NEXUS RAG Chatbot", page_icon="🧠", layout="wide")

inject_theme()
render_hero()
section_label("Conversation")

def display_source_citations(sources):
    if sources:
        with st.expander("Verified Source Citations"):
            for idx, doc in enumerate(sources):
                raw_path = doc.metadata.get('source', 'Unknown Document')
                
                # Check if it's a website URL
                if raw_path.startswith("http://") or raw_path.startswith("https://"):
                    st.markdown(f"**Source {idx + 1} (Web):** [{raw_path}]({raw_path})")
                else:
                    # It's a local file path, extract just the filename
                    filename = os.path.basename(raw_path)
                    st.markdown(f"**Source Document {idx + 1}:** `{filename}`")
                
                # Display the extracted text content snippet
                st.caption(f"\"{doc.page_content.strip()}\"")
                
                if idx < len(sources) - 1:
                    st.markdown("---")

# sidebar for doc upload 
with st.sidebar:
    st.header("Knowledge Base")
    st.write("Add new files to your vector knowledge base.")
    uploaded_files = st.file_uploader(
        "Choose a file", 
        type=["txt", "pdf", "docx"], 
        accept_multiple_files=True
    )
    
    if uploaded_files:
        if st.button("Process & Index Document", use_container_width=True):
            for uploaded_file in uploaded_files:
                file_name = uploaded_file.name
                file_extension = os.path.splitext(file_name)[1].lower()
            
                with st.spinner(f"Splitting and indexing '{file_name}'..."):
                    try:
                        with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as temp_file:
                            temp_file.write(uploaded_file.getvalue())
                            temp_file_path = temp_file.name
                        index_file_to_typesense(temp_file_path, real_filename=file_name)
                        os.remove(temp_file_path)
                    except Exception as e:
                        st.error(f"Failed to process '{file_name}' : {e}")
                    
                    # Clear out old pipeline states so it initializes with the newly added chunks
            if "rag_pipeline" in st.session_state:
                    del st.session_state["rag_pipeline"]
            st.rerun()

#   new and unique session key or ids
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "ui_messages" not in st.session_state:
    st.session_state.ui_messages = [
        {"role": "assistant", "content": "Hello! I have loaded your knowledge base. Ask away, or upload a new file!"}
    ]

#lazy-load and rebuild the RAG pipeline inside session state
if "rag_pipeline" not in st.session_state:
    retriever,latency = create_retriever(TOP_K)
    print(f"Retriever initialization latency: {latency:.4f} seconds")
    st.session_state.rag_pipeline = RAGPipeline(retriever)

rag = st.session_state.rag_pipeline

# render historical interface items on-screen
for message in st.session_state.ui_messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if "sources" in message:
            display_source_citations(message["sources"])

#Capture live user interaction input
if user_query := st.chat_input("Ask a question about your documents..."):
    
    with st.chat_message("user"):
        st.markdown(user_query)
    st.session_state.ui_messages.append({"role": "user", "content": user_query})

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
    
                rag = st.session_state.rag_pipeline

                result = rag.ask(user_query, session_id=st.session_state.session_id)
                answer = result["answer"]
                sources = result["sources"]

                st.markdown(answer)
                display_source_citations(sources)
                
                # Save datpackage into the historical state structure
                st.session_state.ui_messages.append({
                    "role": "assistant", 
                    "content": answer,
                    "sources": sources
                })
            except Exception as e:
                st.error(f"An error occurred while generating an answer: {e}")
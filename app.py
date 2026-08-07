import streamlit as st
import sys
import os

# Ensure src directory is in Python path
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from src.query_engine import HybridRAGEngine

# Page configuration
st.set_page_config(
    page_title="TN Government Schemes AI Assistant",
    page_icon="🏛️",
    layout="wide"
)

st.title("🏛️ Tamil Nadu Schemes Hybrid RAG Chatbot")
st.caption("Powered by FAISS Vector Database + NetworkX Knowledge Graph + OpenAI")

# Initialize Engine in Streamlit Session Cache
@st.cache_resource
def load_engine():
    return HybridRAGEngine()

with st.spinner("Loading Hybrid Search Engine & Knowledge Graph..."):
    engine = load_engine()

# Initialize Chat History
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Hello! I am your AI assistant for Tamil Nadu Government Schemes. How can I help you today?"}
    ]

# Display Chat History
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# User Chat Input
if prompt := st.chat_input("Ask a question about TN Schemes (e.g., What schemes are available for women?)..."):
    # Add User Message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Generate Response
    with st.chat_message("assistant"):
        with st.spinner("Searching Vector Store & Knowledge Graph..."):
            result = engine.answer_query(prompt)
            st.markdown(result["answer"])
            
            # Expanders for transparent Hybrid Debugging
            with st.expander("🔍 View Retrieved Vector Passages"):
                st.text(result["vector_context"])
            with st.expander("🕸️ View Knowledge Graph Triples"):
                st.text(result["graph_context"])

    # Save Assistant Response
    st.session_state.messages.append({"role": "assistant", "content": result["answer"]})
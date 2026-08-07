import os
import json
import re
import pickle
import networkx as nx
from typing import List, Dict

from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS
from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings
from dotenv import load_dotenv

# Load environment variables (API Keys)
load_dotenv()

# Path definitions
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "data", "schemes.json")
INDEX_DIR = os.path.join(BASE_DIR, "index")
FAISS_PATH = os.path.join(INDEX_DIR, "faiss_index")
GRAPH_PATH = os.path.join(INDEX_DIR, "graph_index.pkl")

os.makedirs(INDEX_DIR, exist_ok=True)


def clean_scheme_text(raw_text: str) -> str:
    """Removes website noise, accessibility menus, headers, and footers."""
    if not raw_text:
        return ""
    
    # Remove recurring web headers/footers noise
    noise_patterns = [
        r"Screen Reader Access.*?(?=Scheme Details:|$)",
        r"Content owned and Maintained by:.*",
        r"Site Designed and Developed by:.*",
        r"Queries/Comments regarding the content.*",
        r"Disclaimer \| Privacy.*",
        r"Accessibility Options.*",
        r"தமிழ்த்தாய் வாழ்த்து.*"
    ]
    
    cleaned = raw_text
    for pattern in noise_patterns:
        cleaned = re.sub(pattern, "", cleaned, flags=re.DOTALL | re.IGNORECASE)
    
    # Clean whitespace
    cleaned = re.sub(r'\n+', '\n', cleaned).strip()
    return cleaned


def build_clean_documents(schemes: List[Dict]) -> List[Document]:
    """Transforms raw JSON schemes into clean LangChain Documents with Metadata."""
    docs = []
    
    for item in schemes:
        name = item.get("scheme_name", "Unknown Scheme")
        dept = item.get("department", "Agriculture Department")
        url = item.get("url", "")
        cleaned_text = clean_scheme_text(item.get("raw_text", ""))
        
        # Formulate a structured content string optimal for LLM & Embeddings
        content = (
            f"Scheme Name: {name}\n"
            f"Department: {dept}\n"
            f"Content Details:\n{cleaned_text}"
        )
        
        doc = Document(
            page_content=content,
            metadata={
                "scheme_name": name,
                "department": dept,
                "url": url
            }
        )
        docs.append(doc)
        
    return docs


def build_knowledge_graph(schemes: List[Dict]) -> nx.DiGraph:
    """
    Builds a Knowledge Graph (NetworkX) linking Schemes to key entities:
    - Scheme -> [PROVIDED_BY] -> Department
    - Scheme -> [TARGETS] -> Beneficiaries
    - Scheme -> [AVAILABLE_IN] -> Districts
    - Scheme -> [APPLY_TO] -> Authority
    """
    G = nx.DiGraph()
    
    for item in schemes:
        scheme_name = item.get("scheme_name", "").strip()
        if not scheme_name:
            continue
            
        dept = item.get("department", "Agriculture Department").strip()
        text = item.get("raw_text", "")
        
        # 1. Add Scheme Node
        G.add_node(scheme_name, type="Scheme")
        
        # 2. Add Department Node & Relationship
        G.add_node(dept, type="Department")
        G.add_edge(scheme_name, dept, relation="PROVIDED_BY")
        
        # 3. Extract Officials / Application authorities from text
        officials = [
            "Assistant Agricultural Officer",
            "Agricultural Officer",
            "Deputy Agricultural Officer",
            "Assistant Director of Agriculture",
            "Joint Director of Agriculture"
        ]
        for official in officials:
            if official.lower() in text.lower():
                G.add_node(official, type="Authority")
                G.add_edge(scheme_name, official, relation="APPLY_TO")
                
        # 4. Extract Districts mentioned in text
        tn_districts = [
            "Coimbatore", "Dindigul", "Erode", "Dharmapuri", "Krishnagiri", 
            "Namakkal", "Perambalur", "Virudhunagar", "Theni", "Villupuram", 
            "Vellore", "Salem", "Pudukkottai", "Madurai", "Sivagangai", 
            "Trichy", "Tirunelveli", "Thoothukudi", "Chennai", "Thanjavur"
        ]
        for dist in tn_districts:
            if dist.lower() in text.lower():
                G.add_node(dist, type="District")
                G.add_edge(scheme_name, dist, relation="AVAILABLE_IN")
                
        # 5. Target Beneficiaries
        if "women" in text.lower():
            G.add_node("Women Farmers", type="Beneficiary")
            G.add_edge(scheme_name, "Women Farmers", relation="TARGETS")
        if "sc/st" in text.lower() or "sc" in text.lower():
            G.add_node("SC/ST Farmers", type="Beneficiary")
            G.add_edge(scheme_name, "SC/ST Farmers", relation="TARGETS")
        if "small/marginal" in text.lower() or "small farmer" in text.lower():
            G.add_node("Small & Marginal Farmers", type="Beneficiary")
            G.add_edge(scheme_name, "Small & Marginal Farmers", relation="TARGETS")

    return G


def run_indexing():
    print("📂 Loading scraped scheme data...")
    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"Cannot find {DATA_PATH}. Run scraper.py first!")
        
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        schemes = json.load(f)
        
    print(f"✅ Loaded {len(schemes)} schemes.")
    
    # --- STEP 1: Process & Clean Documents ---
    print("\n🧹 Cleaning text and preparing document chunks...")
    docs = build_clean_documents(schemes)
    
    # --- STEP 2: Build & Save Vector Index (FAISS) ---
    print("⚡ Building FAISS Vector Index using OpenAI Embeddings...")
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    vectorstore = FAISS.from_documents(docs, embeddings)
    vectorstore.save_local(FAISS_PATH)
    print(f"✅ FAISS Vector Index saved to: {FAISS_PATH}")
    
    # --- STEP 3: Build & Save Knowledge Graph (NetworkX) ---
    print("\n🕸️ Constructing Knowledge Graph triples (Entities & Edges)...")
    kg_graph = build_knowledge_graph(schemes)
    
    with open(GRAPH_PATH, "wb") as f:
        pickle.dump(kg_graph, f)
        
    print(f"✅ Knowledge Graph saved to: {GRAPH_PATH}")
    print(f"📊 Graph Summary: {kg_graph.number_of_nodes()} Nodes, {kg_graph.number_of_edges()} Edges created.")
    print("\n🚀 Ready for Step 3: Hybrid Retrieval Engine & Streamlit UI!")


if __name__ == "__main__":
    run_indexing()
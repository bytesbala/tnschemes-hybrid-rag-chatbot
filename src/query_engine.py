import os
import pickle
import networkx as nx
from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import ChatPromptTemplate, PromptTemplate

load_dotenv()

# File paths to saved indexes
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_DIR = os.path.join(BASE_DIR, "index")
FAISS_PATH = os.path.join(INDEX_DIR, "faiss_index")
GRAPH_PATH = os.path.join(INDEX_DIR, "graph_index.pkl")

class HybridRAGEngine:
    def __init__(self):
        print("⚡ Loading FAISS Vector Index...")
        self.embeddings = OpenAIEmbeddings()
        self.vectorstore = FAISS.load_local(
            FAISS_PATH, 
            self.embeddings, 
            allow_dangerous_deserialization=True
        )
        
        print("🕸️ Loading Knowledge Graph...")
        with open(GRAPH_PATH, "rb") as f:
            self.graph = pickle.load(f)
            
        self.llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.2)
        
    def _get_vector_context(self, query: str, k: int = 3) -> str:
        """Retrieves semantic text passages from FAISS."""
        docs = self.vectorstore.similarity_search(query, k=k)
        return "\n\n".join([f"Passage {i+1}:\n{doc.page_content}" for i, doc in enumerate(docs)])

    def _get_graph_context(self, query: str) -> str:
        """Retrieves relevant entity-relationship triples from NetworkX graph."""
        query_words = set(query.lower().split())
        extracted_triples = []

        # Find nodes in the graph that match query words
        matched_nodes = []
        for node in self.graph.nodes():
            if any(word in str(node).lower() for word in query_words if len(word) > 3):
                matched_nodes.append(node)

        # Retrieve connected edges for matched nodes
        for node in matched_nodes[:5]:  # limit to top 5 matching nodes
            # Outgoing edges
            for neighbor in self.graph.neighbors(node):
                edge_data = self.graph.get_edge_data(node, neighbor)
                rel = edge_data.get("relation", "RELATED_TO") if edge_data else "RELATED_TO"
                extracted_triples.append(f"({node}) --[{rel}]--> ({neighbor})")

        if not extracted_triples:
            return "No specific graph relationships matched the query."
        
        return "\n".join(extracted_triples[:15]) # Return top 15 triples

    def answer_query(self, query: str) -> dict:
        """Executes Hybrid RAG query and returns generated response + sources."""
        vector_context = self._get_vector_context(query)
        graph_context = self._get_graph_context(query)

        prompt_template = ChatPromptTemplate.from_template("""
You are an expert AI assistant specializing in Tamil Nadu Government Schemes.
Answer the user's question accurately using the provided hybrid context.

--- VECTOR RETRIEVAL CONTEXT ---
{vector_context}

--- KNOWLEDGE GRAPH RELATIONS ---
{graph_context}

User Question: {query}

Instructions:
1. Provide a clear, well-structured, and helpful answer.
2. Highlight eligibility, benefits, and application steps if applicable.
3. Keep the tone professional and helpful.

Answer:
""")

        chain = prompt_template | self.llm
        response = chain.invoke({
            "vector_context": vector_context,
            "graph_context": graph_context,
            "query": query
        })

        return {
            "answer": response.content,
            "vector_context": vector_context,
            "graph_context": graph_context
        }

if __name__ == "__main__":
    # Test query run
    engine = HybridRAGEngine()
    result = engine.answer_query("What schemes are available for farmers?")
    print("\n--- ANSWER ---")
    print(result["answer"])
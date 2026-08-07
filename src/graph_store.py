# src/graph_store.py
import json
import networkx as nx


class KnowledgeGraphEngine:

  def __init__(self):
    self.graph = nx.DiGraph()

  def build_graph_from_schemes(self, json_file: str):
    with open(json_file, "r", encoding="utf-8") as f:
      schemes = json.load(f)

    for s in schemes:
      title = s.get("title")
      dept = s.get("department", "Agriculture")

      if not title:
        continue

      # Node 1: Scheme
      self.graph.add_node(title, type="Scheme")
      # Node 2: Department
      self.graph.add_node(dept, type="Department")

      # Relationship
      self.graph.add_edge(title, dept, relation="MANAGED_BY")

      # Extraction of key entities (e.g., subsidy, loan, eligibility)
      text = s.get("raw_text", "").lower()
      if "subsidy" in text:
        self.graph.add_node("Subsidy Benefit", type="Benefit")
        self.graph.add_edge(title, "Subsidy Benefit", relation="PROVIDES")
      if "small farmer" in text or "marginal farmer" in text:
        self.graph.add_node("Small & Marginal Farmers", type="TargetGroup")
        self.graph.add_edge(
            title, "Small & Marginal Farmers", relation="TARGETS"
        )

    print(
        f"Knowledge Graph created with {self.graph.number_of_nodes()} nodes"
        f" and {self.graph.number_of_edges()} edges."
    )

  def query_graph_context(self, query: str) -> str:
    """Find matching nodes in the graph and return explicit relational context."""
    context_triples = []
    query_lower = query.lower()

    for node in self.graph.nodes():
      if str(node).lower() in query_lower:
        # Get immediate graph neighbors (1-hop traversal)
        for neighbor in self.graph.neighbors(node):
          edge_data = self.graph.get_edge_data(node, neighbor)
          relation = edge_data.get("relation", "RELATED_TO")
          context_triples.append(f"({node}) --[{relation}]--> ({neighbor})")

    return "\n".join(context_triples) if context_triples else "No direct graph context found."
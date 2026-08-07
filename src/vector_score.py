# src/vector_store.py
import json
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter


def build_vector_store(json_file: str, save_path: str = "vector_db"):
  with open(json_file, "r", encoding="utf-8") as f:
    schemes = json.load(f)

  docs = []
  for idx, s in enumerate(schemes):
    if s.get("raw_text"):
      docs.append(
          Document(
              page_content=f"Scheme Title: {s['title']}\nContent:"
              f" {s['raw_text']}",
              metadata={"source_url": s["url"], "title": s["title"]},
          )
      )

  # Chunking optimized for entity & semantic balance
  text_splitter = RecursiveCharacterTextSplitter(
      chunk_size=600, chunk_overlap=120
  )
  split_docs = text_splitter.split_documents(docs)

  embeddings = OpenAIEmbeddings()  # or GoogleGenerativeAIEmbeddings / HuggingFace
  vectorstore = FAISS.from_documents(split_docs, embeddings)
  vectorstore.save_local(save_path)
  print(
      f"FAISS Vector Store built with {len(split_docs)} chunks and saved to"
      f" '{save_path}'."
  )
  return vectorstore
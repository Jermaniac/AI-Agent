import chromadb

from sentence_transformers import SentenceTransformer

client = chromadb.PersistentClient("./chroma_db")

collection = client.get_or_create_collection("business")

model = SentenceTransformer("all-MiniLM-L6-v2")
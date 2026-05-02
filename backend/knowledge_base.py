import os
import chromadb
from sentence_transformers import SentenceTransformer

CHROMA_PATH = os.path.join(os.path.dirname(__file__), "../data/chroma_store")
KB_FOLDER   = os.path.join(os.path.dirname(__file__), "../data/knowledge_base")

print("Loading embedding model (CPU)...")
embedder   = SentenceTransformer("all-MiniLM-L6-v2", device="cpu")
db_client  = chromadb.PersistentClient(path=CHROMA_PATH)
collection = db_client.get_or_create_collection(
    name="telecom_kb",
    metadata={"hnsw:space": "cosine"}
)
print("Embedding model ready.")


def load_kb():
    if collection.count() > 0:
        print(f"KB already loaded — {collection.count()} chunks.")
        return

    if not os.path.exists(KB_FOLDER):
        print(f"KB folder not found: {KB_FOLDER}")
        return

    txt_files = sorted([f for f in os.listdir(KB_FOLDER) if f.endswith(".txt")])
    if not txt_files:
        print("No .txt files found in knowledge_base folder.")
        return

    all_chunks, all_ids, all_metas = [], [], []

    for filename in txt_files:
        filepath = os.path.join(KB_FOLDER, filename)
        with open(filepath, encoding="utf-8") as f:
            content = f.read()

        paragraphs = [p.strip() for p in content.split("\n\n") if len(p.strip()) > 20]

        for i, para in enumerate(paragraphs):
            all_chunks.append(para)
            all_ids.append(f"{filename}_p{i}")
            all_metas.append({"source": filename, "chunk": i})

    if not all_chunks:
        print("No content found in KB files.")
        return

    print(f"Embedding {len(all_chunks)} chunks from {len(txt_files)} files...")
    embeddings = embedder.encode(all_chunks, show_progress_bar=True).tolist()

    collection.add(
        ids=all_ids,
        documents=all_chunks,
        embeddings=embeddings,
        metadatas=all_metas
    )
    print(f"KB loaded — {len(all_chunks)} chunks stored.")


def search(query: str, n_results: int = 2) -> str:
    if collection.count() == 0:
        return "Knowledge base not loaded."

    query_vec = embedder.encode([query]).tolist()

    results = collection.query(
        query_embeddings=query_vec,
        n_results=min(n_results, collection.count()),
        include=["documents", "metadatas"]
    )

    docs  = results["documents"][0]
    metas = results["metadatas"][0]

    if not docs:
        return "No relevant policy found."

    return "\n\n---\n\n".join(
        f"[{meta['source']}]\n{doc}"
        for doc, meta in zip(docs, metas)
    )
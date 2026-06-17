import httpx, json
from shared.embedding import embedding_service
import asyncio

async def test():
    # Embed question
    q_emb = await embedding_service.embed_text("Скільки гуртожитків в університеті?")
    print(f"Embedding dim: {len(q_emb)}")

    # Get collection UUID
    r1 = httpx.get("http://chromadb:8000/api/v1/collections/kb_faq")
    cid = r1.json()["id"]
    print(f"Collection ID: {cid}")

    # Query
    r2 = httpx.post(f"http://chromadb:8000/api/v1/collections/{cid}/query", json={
        "query_embeddings": [q_emb],
        "n_results": 3,
        "include": ["documents", "distances", "metadatas"]
    })
    print(f"Status: {r2.status_code}")
    if r2.status_code == 200:
        data = r2.json()
        for i, doc in enumerate(data["documents"][0]):
            dist = data["distances"][0][i]
            meta = data["metadatas"][0][i]
            score = max(0.0, 1.0 - (dist / 2.0))
            print(f"  [{i}] dist={dist:.4f} score={score:.4f} domain={meta.get('domain','?')}")
            print(f"      {doc[:120]}...")
    else:
        print(r2.text)

asyncio.run(test())

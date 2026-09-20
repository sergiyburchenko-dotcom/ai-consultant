import httpx, json, asyncio

async def test_rag():
    chroma_url = "http://chromadb:8000"
    llm_url = "http://llm-service:8004"
    query = "Які документи потрібні для вступу?"

    # 1. Embed the query
    print(f"Query: {query}")
    print("\n1. Embedding query...")
    async with httpx.AsyncClient(timeout=30) as client:
        emb_resp = await client.post(f"{llm_url}/v1/embeddings", json={
            "model": "nomic-embed-text",
            "input": query
        })
        embedding = emb_resp.json()['data'][0]['embedding']
        print(f"   Embedding dim: {len(embedding)}")

        # 2. Query kb_admission
        print("\n2. Querying kb_admission...")
        col_resp = await client.get(f"{chroma_url}/api/v1/collections")
        collections = col_resp.json()

        for col in collections:
            if col['name'] in ['kb_faq', 'kb_admission', 'kb_faculty']:
                print(f"\n   Collection: {col['name']}")
                q_resp = await client.post(f"{chroma_url}/api/v1/collections/{col['id']}/query", json={
                    "query_embeddings": [embedding],
                    "n_results": 3
                })
                q_data = q_resp.json()
                docs = q_data.get('documents', [[]])[0]
                distances = q_data.get('distances', [[]])[0]
                for i, (doc, dist) in enumerate(zip(docs, distances)):
                    score = max(0.0, min(1.0, 1.0 - dist / 2.0))
                    print(f"   [{score:.2f}] {doc[:120]}...")

asyncio.run(test_rag())

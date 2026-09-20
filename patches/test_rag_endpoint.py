import httpx, json

query = {
    "question": "Які документи потрібні для вступу?",
    "top_k": 5
}

resp = httpx.post("http://backend:8000/api/v1/rag/query", json=query, timeout=30)
result = resp.json()

print(f"Question: {result['question']}")
print(f"Results: {result['total']}")
for r in result['results']:
    print(f"\n  [{r['score']:.2f}] ({r['collection']})")
    print(f"  {r['text'][:150]}...")

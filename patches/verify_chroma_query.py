import urllib.request, json

# Get all collections
resp = urllib.request.urlopen("http://localhost:8000/api/v1/collections", timeout=5)
collections = json.loads(resp.read())

for col in collections:
    cid = col['id']
    name = col['name']
    count_resp = urllib.request.urlopen(f"http://localhost:8000/api/v1/collections/{cid}/count", timeout=5)
    count = json.loads(count_resp.read())
    print(f"  {name}: count={count}")

    # Try a query to see if data exists
    if count == 0:
        # Try a dummy query
        data = json.dumps({"query_embeddings": [[0.0] * 768], "n_results": 1}).encode()
        req = urllib.request.Request(f"http://localhost:8000/api/v1/collections/{cid}/query", data=data, headers={"Content-Type": "application/json"})
        try:
            qresp = urllib.request.urlopen(req, timeout=5)
            qdata = json.loads(qresp.read())
            docs = qdata.get('documents', [[]])[0]
            print(f"    -> query returned {len(docs)} docs: {docs[0][:100] if docs else 'empty'}")
        except Exception as e:
            print(f"    -> query error: {e}")

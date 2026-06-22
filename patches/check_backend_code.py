import os

# Check if rag.py exists in the backend
rag_path = "/app/api/v1/endpoints/rag.py"
if os.path.exists(rag_path):
    print(f"rag.py exists: {os.path.getsize(rag_path)} bytes")
    with open(rag_path) as f:
        content = f.read()
    if "_embed_text" in content:
        print("New code detected (has _embed_text)")
    else:
        print("Old code detected")
        print(content[:200])
else:
    print("rag.py NOT FOUND")

# Check __init__.py
init_path = "/app/api/v1/__init__.py"
with open(init_path) as f:
    init_content = f.read()
if "rag" in init_content:
    print("\n__init__.py includes rag router")
else:
    print("\n__init__.py does NOT include rag router")
    print(init_content)

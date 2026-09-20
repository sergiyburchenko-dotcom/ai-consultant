import asyncio
import sys
sys.path.insert(0, '/app')
from shared.rag_client import MultiCollectionRAG

async def test():
    rag = MultiCollectionRAG()
    result = await rag.query_all("Скільки гуртожитків в університеті?")
    print(f"Answer sources: {len(result)} results")
    for r in result[:3]:
        print(f"  [{r.get('domain', 'unknown')}] score={r.get('score', 0):.3f}: {r.get('text', '')[:150]}...")

asyncio.run(test())

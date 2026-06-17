import asyncio, sys
sys.path.insert(0, '/app')
from shared.rag_client import MultiCollectionRAG

async def test():
    rag = MultiCollectionRAG()
    
    tests = [
        "Скільки гуртожитків в університеті?",
        "Які документи потрібні для вступу на бакалаврат?",
        "Які освітні програми є на факультеті комп'ютерних наук?",
        "Як зв'язатися з приймальною комісією?",
        "Яка вартість навчання на контракті?",
    ]
    
    for q in tests:
        result = await rag.query_all(q, top_k_per_domain=2)
        print(f"\nQ: {q}")
        if result:
            top = result[0]
            print(f"  Best: [{top['domain']}] score={top['score']:.3f}: {top['text'][:100]}...")
        else:
            print("  No results")

asyncio.run(test())

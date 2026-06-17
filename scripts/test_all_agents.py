import asyncio, sys
sys.path.insert(0, '/app')
from shared.rag_client import MultiCollectionRAG

async def test():
    rag = MultiCollectionRAG()
    
    tests = {
        "faq": [
            "Скільки студентів навчається в університеті?",
            "Хто ректор університету?",
            "Коли був заснований Каразінський університет?",
        ],
        "admission": [
            "Які документи потрібні для вступу на бакалаврат?",
            "Коли закінчується подання заяв на бюджет?",
            "Яка вартість навчання на контракті?",
        ],
        "faculty": [
            "Які освітні програми є на факультеті комп'ютерних наук?",
            "Які факультети є в університеті?",
            "Де знаходиться юридичний факультет?",
        ],
        "career": [
            "Де може працювати випускник факультету іноземних мов?",
            "Яка середня зарплата випускників?",
            "Є програми стажування за кордоном?",
        ],
        "documents": [
            "Які документи потрібні для вступу в магістратуру?",
            "Де знаходиться приймальна комісія?",
            "Як подати документи електронно?",
        ],
    }
    
    for domain, questions in tests.items():
        print(f"\n{'='*60}")
        print(f"АГЕНТ: {domain.upper()}")
        print(f"{'='*60}")
        for q in questions:
            result = await rag.query_all(q, top_k_per_domain=1)
            # Filter results by domain
            domain_results = [r for r in result if r.get('domain') == domain]
            if domain_results:
                top = domain_results[0]
                print(f"\n  Q: {q}")
                print(f"  Score: {top['score']:.3f}")
                print(f"  Answer: {top['text'][:150]}...")
            else:
                # Try all domains
                if result:
                    top = result[0]
                    print(f"\n  Q: {q}")
                    print(f"  Score: {top['score']:.3f} (from {top['domain']})")
                    print(f"  Answer: {top['text'][:150]}...")
                else:
                    print(f"\n  Q: {q}")
                    print(f"  NO RESULTS")

asyncio.run(test())

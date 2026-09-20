"""P8-S4: 10 concurrent WS chat clients."""
import asyncio, json, sys, time
import websockets

N = int(sys.argv[1]) if len(sys.argv) > 1 else 10
Q = "Привіт, хто ти?"

async def client(i):
    t0 = time.time()
    rec = {"id": i, "ok": False}
    try:
        async with websockets.connect(
            "ws://localhost:80/ws/api/v1/chat/ws", open_timeout=15, max_size=2**20
        ) as ws:
            session = json.loads(await asyncio.wait_for(ws.recv(), timeout=10))
            await asyncio.sleep(i * 0.2)
            t_send = time.time()
            await ws.send(json.dumps({
                "type": "message", "message": Q,
                "session_id": session.get("session_id"),
            }))
            first = None
            async for raw in ws:
                resp = json.loads(raw)
                t = resp.get("type", "?")
                if t == "content" and first is None:
                    first = time.time() - t_send
                elif t == "end":
                    rec.update(ok=True, first=round(first or -1, 1),
                               total=round(time.time() - t_send, 1),
                               agent=resp.get("agent_type"))
                    break
                elif t == "error":
                    rec["err"] = str(resp.get("error"))[:100]
                    break
    except Exception as e:
        rec["err"] = f"{type(e).__name__}: {str(e)[:80]}"
    rec["wall"] = round(time.time() - t0, 1)
    return rec

async def main():
    t0 = time.time()
    results = await asyncio.gather(*[client(i) for i in range(N)])
    ok = [r for r in results if r["ok"]]
    firsts = sorted(r["first"] for r in ok if r["first"] > 0)
    totals = sorted(r["total"] for r in ok)
    def pct(a, p):
        return a[min(len(a) - 1, int(len(a) * p / 100))] if a else -1
    print(f"USERS={N} OK={len(ok)}/{N} wall={round(time.time()-t0,1)}s")
    if firsts:
        print(f"first-token: min={firsts[0]} p50={pct(firsts,50)} p100={firsts[-1]}")
    if totals:
        print(f"total: min={totals[0]} p50={pct(totals,50)} p100={totals[-1]}")
    for r in results:
        if not r["ok"]:
            print(f"  FAIL #{r['id']}: {r.get('err')}")
    json.dump(results, open(f"/tmp/p8s4_n{N}.json", "w"), ensure_ascii=False, indent=1)

asyncio.run(main())

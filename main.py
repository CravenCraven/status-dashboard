from fastapi import FastAPI
import httpx

app = FastAPI()

@app.get("/healthz")
async def healthz():
    return {"status": "ok"}

@app.get("/cpu")
async def cpu():
    async with httpx.AsyncClient() as client:
        reply = await client.get(
            "http://localhost:9090/api/v1/query",
            params={"query": "1 - avg(rate(node_cpu_seconds_total{mode=\"idle\"}[5m]))"},
        )
    answer = reply.json()
    return {"cpu": float(answer["data"]["result"][0]["value"][1])}

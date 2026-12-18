from fastapi import FastAPI
import httpx
import time
import kr8s.asyncio
import yaml
import os


app = FastAPI()
@app.get("/healthz")
async def healthz():
    return {"status": "ok"}
with open("apps.yaml") as file:
    guest_list = yaml.safe_load(file)
prometheus_url = os.getenv("PROMETHEUS_URL" , "http://localhost:9090")
async def ask_prometheus(query):
    try:
        async with httpx.AsyncClient() as client:
            reply = await client.get(
                f"{prometheus_url}/api/v1/query",
                params={"query": query},
            )
        answer = reply.json()
        return float(answer["data"]["result"][0]["value"][1])
    except Exception:
        return None

async def ask_prometheus_per_app(query):
    try:
        async with httpx.AsyncClient() as client:
            reply = await client.get(
                f"{prometheus_url}/api/v1/query",
                params={"query": query},
            )
        answer = reply.json()
        apps = {}
        for row in answer["data"]["result"]:
            name = row["metric"]["monitor_name"]
            apps[name] = float(row["value"][1])
        return apps
    except Exception:
        return None

async def ask_prometheus_range(query):
    try:
        now = time.time()
        async with httpx.AsyncClient() as client:
            reply = await client.get(
                f"{prometheus_url}/api/v1/query_range",

                params={"query": query, "start": now - 86400, "end": now, "step": 600},
            )
        answer = reply.json()
        points = []
        for pair in answer["data"]["result"][0]["values"]:
            points.append([pair[0], float(pair[1])])
        return points
    except Exception:
        return None

async def ask_kubernetes_nodes():
    try:
        nodes = [node async for node in kr8s.asyncio.get("nodes")]
        ready = 0
        statuses = []
        for node in nodes:
            node_ready = False
            for check in node.status.conditions:
                if check.type == "Ready" and check.status == "True":
                    ready = ready + 1
                    node_ready = True
            statuses.append({"name": node.name, "ready": node_ready})
        return {"ready": ready, "total": len(nodes), "statuses": statuses} 
    except Exception:
        return {"ready": None, "total": None, "statuses": None}

async def ask_kubernetes_pods():
    try:
        pods = [pod async for pod in kr8s.asyncio.get("pods", namespace=kr8s.ALL)]
        running = 0
        for pod in pods:
            if pod.status.phase == "Running":
                running = running + 1
        return running
    except Exception:
        return None

async def ask_kubernetes_apps():
    try:
        pods = [pod async for pod in kr8s.asyncio.get("pods", namespace=kr8s.ALL)]
        apps = {}
        for pod in pods:
            name = pod.labels.get("app") or pod.labels.get("app.kubernetes.io/name")
            if name is None:
                continue
            if name not in apps:
                apps[name] = {"name": name, "pods": 0, "running": 0}
            apps[name]["pods"] = apps[name]["pods"] + 1
            if pod.status.phase == "Running":
                apps[name]["running"] = apps[name]["running"] + 1
        return list(apps.values())
    except Exception:
        return None

async def ask_kubernetes_jobs():
    try:
        cronjobs = [job async for job in kr8s.asyncio.get("cronjobs", namespace=kr8s.ALL)]
        jobs = []
        for job in cronjobs:
            last_run = job.status.get("lastScheduleTime")
            last_success = job.status.get("lastSuccessfulTime")
            ok = last_run is not None and last_success is not None and last_success >= last_run
            jobs.append({"name": job.name, "last_run": last_run, "ok": ok})
        return jobs
    except Exception:
        return None

def pick_cards(entries, found):
    missing = {"pods": 0, "running": 0}
    if found is None:
        found = []
        missing = {"pods": None, "running": None}
    by_name = {}
    for item in found:
        by_name[item["name"]] = item
    cards = []
    for entry in entries:
        match = by_name.get(entry["app"], missing)
        cards.append({"title": entry["title"], "description": entry["description"], "pods": match["pods"], "running": match["running"]})
    return cards

heat_lamp = {"tray": None, "made": 0}

@app.get("/status")
async def status():
    if time.time() - heat_lamp["made"] < 30:
        return heat_lamp["tray"]
    nodes = await ask_kubernetes_nodes()
    found = await ask_kubernetes_apps()
    tray = {
        "cpu": await ask_prometheus("1 - avg(rate(node_cpu_seconds_total{mode=\"idle\"}[5m]))"),
        "memory": await ask_prometheus("1 - sum(node_memory_MemAvailable_bytes) / sum(node_memory_MemTotal_bytes)"),
    
        "restarts": await ask_prometheus("sum(increase(kube_pod_container_status_restarts_total[24h]))"),
        "tunnel": await ask_prometheus("sum(cloudflared_tunnel_ha_connections)"),
        "postgres": await ask_prometheus("sum(up{namespace=~\"applications|scorecard|wallabag|brasil\"})"),

        "uptime": await ask_prometheus("avg(avg_over_time((monitor_status{monitor_type=\"http\", monitor_name!~\"Authentik|pgAdmin\"} < 2)[90d:1m]))"),
        "services": await ask_prometheus_per_app("avg_over_time((monitor_status{monitor_type=\"http\", monitor_name!~\"Authentik|pgAdmin\"} < 2)[7d:1m])"),
        "cpu_chart": await ask_prometheus_range("1 - avg(rate(node_cpu_seconds_total{mode=\"idle\"}[5m]))"),
        "nodes_ready": nodes["ready"],
        "nodes_total": nodes["total"],
        "pods_running": await ask_kubernetes_pods(),
        "node_status": nodes["statuses"],
        "apps": pick_cards(guest_list["apps"], found),
        "brasil": pick_cards(guest_list["brasil"], found),
        "live_apps": len(guest_list["apps"]),
        "inbound_ports": guest_list["inbound_ports"], 
        "security": guest_list["security"],
        "jobs": await ask_kubernetes_jobs(),
        "updated": time.time(),
        }
    heat_lamp["tray"] = tray
    heat_lamp["made"] = time.time()
    return tray

app.frontend("/", directory="static")

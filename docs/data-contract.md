# Data contract

| Name on the page | What it means | Source | Query or API call | Tested? |
|---|---|---|---|---|
| NODES READY  | |Kubernetes API | | |
| PODS RUNNING | |Kubernetes API | | |
| CLUSTER CPU | |Prometheus |1 - avg(rate (node_cpu_seconds_total{mode="idle"}[5m])) |Yes |
| CLUSTER MEMORY | |Prometheus|1 - sum(node_memory_MemAvailable_bytes) / sum(node_memory_MemTotal_bytes) | Yes|
| Pod Restarts | |Prometheus |sum(increase(kube_pod_container_status_restarts_total[24h])) |Yes |
| Live Apps | |By Hand | | |
| Cloudflare Tunnel | |Prometheus |sum(cloudflared_tunnel_ha_connections) |Yes |
| Updated | |The app | | |
| Inbound Ports | |By hand | | | 
| Uptime | |Prometheus |avg(avg_over_time((monitor_status{monitor_type="http", monitor_name!~"Authentik\|pgAdmin"} < 2)[90d:1m])) |Yes |
| Security checklist | |By hand | | |
| App pod count | |Kubernetes | | |
| App health | |Kubernetes | | |
| Grafana CPU chart | |Prometheus |1 - avg(rate(node_cpu_seconds_total{mode="idle"}[5m])) (Graph, 24hr) |Yes | 
| Node status | |Kubernetes | | |
| Service 7-day availability | |Prometheus |avg_over_time((monitor_status{monitor_type="http", monitor_name!~"Authentik\|pgAdmin"} < 2)[7d:1m]) | Yes |
| Job status | |Kubernetes | | |
| Job last run | |Kubernetes | | |
| Postgres clusters up | |Prometheus |sum (up{namespace=~"applications\|scorecard\|wallabag\|brasil"})|Yes | 
| Brasil app health | |Kubernetes | | |
| Brasil app pod count | |Kubernetes | | |




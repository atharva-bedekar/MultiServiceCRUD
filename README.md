# MultiService CRUD

Five small CRUD services plus a one-page UI, for exercising a deployment platform:
separate images, probes, inter-service HTTP calls, Helm chart, Terraform for AKS.
No external APIs, no database, no auth — data lives in memory and resets on restart.

| Service | Port (local) | Env it needs | Notes |
|---|---|---|---|
| `web` | 8000 | `*_URL` for all five | serves the UI and proxies the API paths same-origin |
| `users` | 8001 | – | people who place orders |
| `products` | 8002 | – | catalogue with price and stock |
| `orders` | 8003 | `USERS_URL`, `PRODUCTS_URL` | validates user + product, snapshots `unit_price`/`total` |
| `payments` | 8004 | `ORDERS_URL` | validates the order exists |
| `notifications` | 8005 | – | queued messages, nothing is sent |

The five CRUD services expose the same shape: `GET/POST /<name>`,
`GET/PATCH/DELETE /<name>/{id}`, plus `/healthz`, `/readyz`, `/info`, and OpenAPI docs
at `/docs`.

## Run locally

```bash
docker compose up --build
```

Open <http://localhost:8000> for the UI (add a user, a product, then place an order —
the order shows the price it got from `products`). Each service's Swagger UI is at
`http://localhost:8001/docs` etc.

Or walk the flow from a shell (any shell; adjust quoting for PowerShell):

```bash
USER=$(curl -s -X POST localhost:8001/users -H 'content-type: application/json' \
  -d '{"name":"Ada","email":"ada@example.com"}' | jq -r .id)

PRODUCT=$(curl -s -X POST localhost:8002/products -H 'content-type: application/json' \
  -d '{"name":"Widget","price":9.99,"stock":50}' | jq -r .id)

ORDER=$(curl -s -X POST localhost:8003/orders -H 'content-type: application/json' \
  -d "{\"user_id\":\"$USER\",\"product_id\":\"$PRODUCT\",\"quantity\":3}" | jq -r .id)

curl -s -X POST localhost:8004/payments -H 'content-type: application/json' \
  -d "{\"order_id\":\"$ORDER\",\"amount\":29.97}"

curl -s -X POST localhost:8005/notifications -H 'content-type: application/json' \
  -d '{"channel":"email","recipient":"ada@example.com","message":"order placed"}'
```

The order should come back with `"unit_price": 9.99` and `"total": 29.97` — that only
works if `orders` really reached `users` and `products`.

## Tests

```bash
py -m venv .venv && .venv/Scripts/activate   # or: python -m venv .venv
pip install -r requirements-dev.txt
pytest
```

## Build and push images

One Dockerfile, one image per service (`SERVICE` build arg picks the app module).
Builds need PyPI once; running the images needs no internet at all.

```bash
ACR=$(cd terraform && terraform output -raw acr_login_server)

for svc in web users products orders payments notifications; do
  az acr build --registry "${ACR%%.*}" --image "$svc:1.0.0" --build-arg SERVICE="$svc" .
done
```

Or with plain Docker: `docker build --build-arg SERVICE=orders -t "$ACR/orders:1.0.0" .`
then `docker push`.

## Provision AKS

```bash
cd terraform
az login
terraform init
terraform apply
terraform output kubeconfig_command   # run it
```

Creates a resource group, a 2-node AKS cluster, an ACR, and grants the cluster's
kubelet `AcrPull` on the registry. State is local — use a backend before sharing it.

## Deploy with Helm

```bash
helm upgrade --install multiservice helm/multiservice \
  --set image.registry=$(cd terraform && terraform output -raw acr_login_server) \
  --set image.tag=1.0.0
```

The chart renders 6 Deployments, 6 ClusterIP Services and one Ingress: `/` to `web`,
plus `/users`, `/products`, ... straight to each service. Every pod runs as uid 10001,
non-root, read-only root filesystem, all capabilities dropped, with liveness and
readiness probes. Once the ingress has an address, the UI is at `http://<host>/`.

- No ingress controller in the cluster yet? Set `ingress.enabled=false` and use
  `kubectl port-forward deploy/orders 8003:8000`.
- Point the ingress at a real controller class via `--set ingress.className=...` and a
  DNS name via `--set ingress.host=...`.

## Deliberately left out

Add these only when the platform test needs them: persistence/DB, auth, HPA, PDB,
NetworkPolicy, ServiceAccount + workload identity for the app, TLS, image digests
instead of tags.

# OESCanada Education Forest

AI-powered educational metaverse: **Unity HDRP** gameplay, **React WebXR** portal, **FastAPI** platform, **Claude + LangGraph + MCP** tutoring, **Neo4j** semantic graph, **MySQL** scores, **Redis** multiplayer cache, and **Qdrant** vector memory.

See [docs/platform-architecture.md](docs/platform-architecture.md) for the full system design.

## Quick Start

```bash
cp .env.example .env
docker compose up -d
```

The full Docker Compose stack runs:

- React/Nginx frontend at `http://localhost:8080`
- FastAPI backend at `http://localhost:8000`
- MySQL at `localhost:3306`
- Neo4j Browser at `http://localhost:7474`
- Redis at `localhost:6379`
- Qdrant vector DB at `http://localhost:6333`

## Unity HDRP Game Engine

Primary cinematic gameplay lives in `unity/OESCanadaEducationForest/`. Build WebGL to `frontend/public/unity/` and switch to **Unity HDRP / WebGL** in the web portal.

## Platform API

| Endpoint | Purpose |
|----------|---------|
| `GET /api/v1/platform/info` | Platform capabilities |
| `POST /api/v1/tutor/hint` | Claude adaptive hints |
| `POST /api/v1/mcp/tools` | MCP AI coordination |
| `POST /api/v1/multiplayer/join` | Classroom rooms |

See [docs/platform-architecture.md](docs/platform-architecture.md).

For local development without app containers:

```bash
docker compose up -d mysql neo4j redis

cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Docker Images

Build local images:

```bash
docker build -t oescanada-backend:local ./backend
docker build -t oescanada-frontend:local ./frontend
```

Run the full stack:

```bash
docker compose up --build
```

## Environment

Set `ANTHROPIC_API_KEY` in `.env` to enable Claude question generation. Without it, the backend still runs with OES question source attempts and local fallback questions.

The default OES question source is:

```text
https://applications.oes.com.ng/OESWebApp/
```

## Neo4j

Initialize the semantic graph through the API:

```bash
curl -X POST http://localhost:8000/api/v1/semantic/bootstrap
```

You can also run `infra/neo4j/semantic_graph.cypher` in Neo4j Browser.

## API Docs

FastAPI docs are available at `http://localhost:8000/docs` after the backend starts.

## Users, Roles, And Subscriptions

The frontend now starts at the OES Best Brain-style login screen. Use a real user created through the API, or use the frontend demo admin fallback:

```text
Username: admin
Password: admin
```

Create a user:

```bash
curl -X POST http://localhost:8000/api/v1/users \
  -H "Content-Type: application/json" \
  -d '{"email":"student@example.com","display_name":"OES Student","role":"student"}'
```

Admin endpoints use lightweight headers in this scaffold:

```bash
curl http://localhost:8000/api/v1/admin/users \
  -H "X-Role: admin" \
  -H "X-User-Id: admin-user-id"
```

Create a subscription:

```bash
curl -X POST http://localhost:8000/api/v1/admin/subscriptions \
  -H "Content-Type: application/json" \
  -H "X-Role: admin" \
  -d '{"user_id":"student-user-id","plan":"school","status":"active"}'
```

## Stripe payments

Students can pay online when premium content is required (level 8+, flying carpet, animal shield).

Set in `.env` or GitHub secrets:

```text
STRIPE_SECRET_KEY=sk_test_...
STRIPE_PUBLISHABLE_KEY=pk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...
```

API endpoints:

| Endpoint | Purpose |
|----------|---------|
| `GET /api/v1/billing/config` | Plans and publishable key |
| `POST /api/v1/billing/checkout` | Start Stripe Checkout (`X-User-Id` header) |
| `POST /api/v1/billing/webhook` | Stripe webhook (activate subscription) |

Webhook URL in production:

```text
https://oescanada.hremsoftconsulting.ca/api/v1/billing/webhook
```

## Rate Limiting, Cache, And CDN

Redis is used for API rate limiting and short-lived cache. Tune it with:

```text
REDIS_URL
CACHE_TTL_SECONDS
RATE_LIMIT_REQUESTS
RATE_LIMIT_WINDOW_SECONDS
```

MySQL connection pooling is configured with:

```text
MYSQL_POOL_SIZE
MYSQL_MAX_OVERFLOW
MYSQL_POOL_RECYCLE_SECONDS
```

The frontend Nginx image sets long-lived immutable cache headers for `/assets/*`, gzip compression, and short-lived HTML cache headers. Put CloudFront, Cloudflare, Azure CDN, or another CDN in front of the Kubernetes ingress or Docker frontend URL and cache static assets by path.

## Kubernetes

Kubernetes manifests live in `k8s/`.

Before deployment, copy the example secret and replace placeholder values:

```bash
cp k8s/02-secret.example.yaml k8s/02-secret.yaml
```

Update these image names in `k8s/20-backend.yaml`, `k8s/21-frontend.yaml`, or `k8s/kustomization.yaml`:

```text
ghcr.io/your-org/oescanada-backend:latest
ghcr.io/your-org/oescanada-frontend:latest
```

Deploy:

```bash
kubectl apply -k k8s
```

Check rollout:

```bash
kubectl -n oescanada get pods
kubectl -n oescanada get svc
kubectl -n oescanada get ingress
```

For production, replace `oescanada.example.com` in `k8s/30-ingress.yaml`, configure TLS with your ingress controller, and use a managed MySQL/Neo4j service if you do not want in-cluster databases.

## Terraform on existing k3s (EC2)

To deploy into the **`oes`** namespace on an EC2 instance that already runs k3s and other applications:

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform apply
```

See [terraform/README.md](terraform/README.md) for kubeconfig setup, image loading, and subdomain vs path-prefix ingress options.

## Container auto-deploy (GitHub Actions → EC2 k3s → Terraform)

Push to `main` to build containers, push to GHCR, and run `terraform apply` on your EC2 k3s cluster (`oes` namespace).

**One-time setup:** configure GitHub secrets/variables and expose k3s API port 6443 — see [docs/github-secrets-containers.md](docs/github-secrets-containers.md).

| Secret | Purpose |
|--------|---------|
| `KUBECONFIG` | k3s cluster access from GitHub Actions |
| `MYSQL_PASSWORD` / `MYSQL_ROOT_PASSWORD` | Database containers |
| `NEO4J_PASSWORD` | Neo4j container |
| `GHCR_PAT` | Pull private images on k3s |
| `ANTHROPIC_API_KEY` | Claude AI in backend container |
| `STRIPE_SECRET_KEY` | Stripe subscription checkout |
| `STRIPE_PUBLISHABLE_KEY` | Stripe key exposed to frontend |
| `STRIPE_WEBHOOK_SECRET` | Stripe webhook verification |

| Variable | Purpose |
|----------|---------|
| `EC2_PUBLIC_IP` | EC2 public IP |
| `INGRESS_HOST` | `oescanada.hremsoftconsulting.ca` |

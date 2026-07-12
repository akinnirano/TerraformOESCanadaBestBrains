# Auto-deploy to EC2 k3s via GitHub Actions + Terraform

Every push to `main` triggers:

1. **Build** backend and frontend Docker images
2. **Push** to GitHub Container Registry (GHCR)
3. **Terraform apply** into the **`oes`** namespace on your EC2 k3s cluster

Workflow file: `.github/workflows/deploy-containers.yml`

## One-time setup checklist

### 1. EC2 already has k3s

Confirm Traefik ingress is running (k3s default):

```bash
kubectl get ingressclass
```

### 2. Allow GitHub Actions to reach the k3s API

GitHub-hosted runners must connect to your cluster on port **6443**.

On EC2, ensure k3s trusts your public IP (replace with your EC2 public IP):

```bash
# /etc/rancher/k3s/config.yaml (create if missing)
write-kubeconfig-mode: "0644"
tls-san:
  - "<EC2_PUBLIC_IP>"
  - "oescanada.hremsoftconsulting.ca"
```

Then restart k3s:

```bash
sudo systemctl restart k3s
```

**Security group** on EC2 must allow:

| Port | Purpose |
|------|---------|
| **80 / 443** | Users reach the game via ingress |
| **6443** | GitHub Actions runs `kubectl` + Terraform against k3s |

### 3. Create the KUBECONFIG secret

```bash
ssh ubuntu@<EC2_PUBLIC_IP> "sudo cat /etc/rancher/k3s/k3s.yaml"
```

Edit the output:

- Replace every `127.0.0.1` with `<EC2_PUBLIC_IP>`
- Keep `https://<EC2_PUBLIC_IP>:6443` as the server URL

Paste the **entire file** into GitHub → **Settings → Secrets and variables → Actions → New repository secret** → name: `KUBECONFIG`

The secret must be the full YAML (starts with `apiVersion: v1`, includes `clusters`, `contexts`, `users`). If the secret is empty, the workflow fails with `connection refused` on `localhost:8080`.

### 4. GitHub secrets

| Secret | Required | Purpose |
|--------|----------|---------|
| `KUBECONFIG` | **Yes** | Full kubeconfig (see step 3) |
| `MYSQL_PASSWORD` | **Yes** | MySQL container |
| `MYSQL_ROOT_PASSWORD` | **Yes** | MySQL container |
| `NEO4J_PASSWORD` | **Yes** | Neo4j container |
| `GHCR_PAT` | **Yes** | PAT with `read:packages` so k3s pulls GHCR images |
| `ANTHROPIC_API_KEY` | Recommended | Claude AI in backend container |
| `STRIPE_SECRET_KEY` | **Yes** (payments) | Stripe secret key for checkout |
| `STRIPE_PUBLISHABLE_KEY` | **Yes** (payments) | Stripe publishable key for frontend billing config |
| `STRIPE_WEBHOOK_SECRET` | **Yes** (payments) | Stripe webhook signing secret |

`GITHUB_TOKEN` is automatic — used to build and push images to GHCR.

#### Create GHCR_PAT

1. GitHub → Settings → Developer settings → Personal access tokens
2. Fine-grained or classic token with **`read:packages`**
3. Add as repository secret **`GHCR_PAT`**

### 5. GitHub variables

**Settings → Secrets and variables → Actions → Variables**

| Variable | Example | Purpose |
|----------|---------|---------|
| `EC2_PUBLIC_IP` | `203.0.113.10` | CORS and output hints |
| `INGRESS_HOST` | `oescanada.hremsoftconsulting.ca` | Hostname for ingress (must point DNS → EC2 IP) |

### 6. DNS

Point `INGRESS_HOST` (A record) to your EC2 public IP.

For testing without DNS, add to `/etc/hosts` on your machine:

```text
203.0.113.10  oescanada.hremsoftconsulting.ca
```

## What gets deployed

| Container | Image |
|-----------|--------|
| `backend` | `ghcr.io/<owner>/oescanada-backend:<git-sha>` |
| `frontend` | `ghcr.io/<owner>/oescanada-frontend:<git-sha>` |
| `mysql` | `mysql:8.4` |
| `redis` | `redis:7-alpine` |
| `neo4j` | `neo4j:5` |
| `qdrant` | `qdrant/qdrant:v1.12.5` |

## Stripe payments

Students subscribe via Stripe Checkout when premium features are required.

1. Add `STRIPE_SECRET_KEY`, `STRIPE_PUBLISHABLE_KEY`, and `STRIPE_WEBHOOK_SECRET` to GitHub secrets
2. In Stripe Dashboard → Webhooks, add:

```text
https://oescanada.hremsoftconsulting.ca/api/v1/billing/webhook
```

3. Enable events: `checkout.session.completed`, `customer.subscription.updated`, `customer.subscription.deleted`

| Plan | Price |
|------|-------|
| `school` | $9.99 CAD / month |
| `premium` | $19.99 CAD / month |

## Trigger a deployment

```bash
git push origin main
```

Or manually: **Actions → Build and Deploy Containers → Run workflow**

## Verify after deploy

```bash
kubectl -n oes get pods
curl http://<INGRESS_HOST>/health
curl -X POST http://<INGRESS_HOST>/api/v1/semantic/bootstrap
```

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `connection refused` on **localhost:8080** | **`KUBECONFIG` secret is missing or empty.** Add the full k3s kubeconfig file as a GitHub secret |
| `connection refused` on **6443** | Open EC2 security group port 6443; add `tls-san` for EC2 IP; restart k3s |
| `ImagePullBackOff` | Check `GHCR_PAT`; or make GHCR packages public |
| CORS errors in browser | Confirm `INGRESS_HOST` variable matches the URL you open |
| Workflow fails on first run | GHCR packages are created on first push — re-run the workflow |

## Local development (without GitHub)

```bash
docker compose up -d --build
```

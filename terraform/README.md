# Terraform — OESCanada Education Forest on existing k3s (EC2)

Deploy the full OES game stack into the **`oes`** namespace on an **existing k3s cluster** running on EC2, without disturbing other applications already on that cluster.

## Architecture

```
EC2 (k3s already running)
├── existing-app namespace  ← untouched
├── other workloads         ← untouched
└── oes namespace           ← this Terraform stack
    ├── mysql, redis, neo4j, qdrant
    ├── backend (FastAPI)
    ├── frontend (React/WebGL portal)
    └── ingress (subdomain or path prefix)
```

## Prerequisites

1. **k3s** already installed on EC2 with an ingress controller (Traefik is k3s default).
2. **kubectl** access from your machine to the cluster.
3. **Terraform** >= 1.5.
4. Container images built and available to k3s:
   - On-node: `docker build` + `docker save` + `ctr images import`
   - Or push to GHCR/ECR and set `backend_image` / `frontend_image`.

## 1. Get kubeconfig from EC2

```bash
ssh ubuntu@<EC2_PUBLIC_IP> "sudo cat /etc/rancher/k3s/k3s.yaml" > ~/.kube/k3s-oes.yaml
```

Edit `~/.kube/k3s-oes.yaml` and replace `127.0.0.1` with your EC2 public IP (or private IP if using VPN).

```bash
export KUBECONFIG=~/.kube/k3s-oes.yaml
kubectl get nodes
kubectl get ns   # confirm existing apps are in other namespaces
```

## 2. Build and load images on EC2 (if not using a registry)

```bash
# On EC2
cd /path/to/oesgame
docker build -t oescanada-backend:latest ./backend
docker build -t oescanada-frontend:latest ./frontend

# Import into k3s containerd
docker save oescanada-backend:latest | sudo k3s ctr images import -
docker save oescanada-frontend:latest | sudo k3s ctr images import -
```

## 3. Configure Terraform

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars — set ec2_public_ip, ingress_host, secrets

export TF_VAR_anthropic_api_key="your-claude-key"
export TF_VAR_mysql_password="strong-password"
export TF_VAR_neo4j_password="strong-password"
```

### Coexist with an existing application

| Mode | When to use | Example |
|------|-------------|---------|
| **subdomain** (recommended) | Existing app uses main domain | `oescanada.hremsoftconsulting.ca` → OES game |
| **path_prefix** | Same hostname required | `oes.example.com/oes` → OES game |

Point DNS (or `/etc/hosts`) for the new host to the same EC2 IP.

## 4. Deploy

```bash
terraform init
terraform plan
terraform apply
```

Verify:

```bash
kubectl -n oes get pods
kubectl -n oes get ingress
curl http://oescanada.hremsoftconsulting.ca/health
```

Bootstrap Neo4j semantic graph:

```bash
kubectl -n oes port-forward svc/backend 8000:8000 &
curl -X POST http://localhost:8000/api/v1/semantic/bootstrap
```

## 5. Destroy (namespace only)

```bash
terraform destroy
```

This removes only resources in the `oes` namespace managed by Terraform.

## Variables reference

| Variable | Default | Description |
|----------|---------|-------------|
| `namespace` | `oes` | Isolated namespace |
| `kubeconfig_path` | `~/.kube/config` | Path to k3s kubeconfig |
| `ingress_mode` | `subdomain` | `subdomain` or `path_prefix` |
| `ingress_class_name` | `traefik` | Match your k3s ingress |
| `backend_replicas` | `1` | Scale for shared EC2 |
| `storage_class` | `local-path` | k3s default PVC class |

## Security groups (EC2)

Ensure the EC2 security group allows:

- **80/443** — ingress HTTP(S) to k3s Traefik/nginx
- **6443** — optional, only if kubectl connects directly to API

## Files

| File | Purpose |
|------|---------|
| `namespace.tf` | `oes` namespace |
| `config.tf` | ConfigMap + Secret |
| `datastores.tf` | MySQL, Redis, Neo4j, Qdrant |
| `app.tf` | Backend + Frontend |
| `ingress.tf` | Ingress + optional HPA |

## Updating k8s manifests

The repo also has raw manifests under `k8s/` (namespace `oescanada`). This Terraform stack is the **k3s-on-EC2** deployment path using namespace **`oes`**.

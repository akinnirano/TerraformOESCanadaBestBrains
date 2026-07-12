#!/usr/bin/env bash
set -euo pipefail

# Build images and import them into k3s containerd on the EC2 node.
# Usage: ./scripts/load-images-k3s-ec2.sh [path-to-oesgame]

ROOT="${1:-$(cd "$(dirname "$0")/.." && pwd)}"

echo "Building backend and frontend images..."
docker build -t oescanada-backend:latest "${ROOT}/backend"
docker build -t oescanada-frontend:latest "${ROOT}/frontend"

echo "Importing into k3s..."
docker save oescanada-backend:latest | sudo k3s ctr images import -
docker save oescanada-frontend:latest | sudo k3s ctr images import -

sudo k3s ctr images ls | grep oescanada || true
echo "Done. Set image_pull_policy = IfNotPresent in terraform.tfvars"

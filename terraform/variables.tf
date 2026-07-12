variable "kubeconfig_path" {
  type        = string
  description = "Path to kubeconfig for the existing k3s cluster on EC2."
  default     = "~/.kube/config"
}

variable "kubeconfig_context" {
  type        = string
  description = "Optional kubeconfig context name. Leave empty to use the current context."
  default     = ""
}

variable "namespace" {
  type        = string
  description = "Kubernetes namespace for OESCanada Education Forest."
  default     = "oes"
}

variable "ec2_public_ip" {
  type        = string
  description = "Public IP of the EC2 instance running k3s (used in outputs and CORS hints)."
  default     = ""
}

# Container images — build locally on EC2 or push to a registry reachable from k3s.
variable "backend_image" {
  type        = string
  description = "Backend container image."
  default     = "oescanada-backend:latest"
}

variable "frontend_image" {
  type        = string
  description = "Frontend container image."
  default     = "oescanada-frontend:latest"
}

variable "image_pull_policy" {
  type        = string
  description = "Image pull policy. Use Always for registry-backed CI/CD containers."
  default     = "IfNotPresent"
}

variable "image_pull_secret_name" {
  type        = string
  description = "Optional imagePullSecret for private registry containers (e.g. ghcr-credentials)."
  default     = ""
}

variable "storage_class" {
  type        = string
  description = "StorageClass for PVCs. k3s default is usually local-path."
  default     = "local-path"
}

variable "backend_replicas" {
  type        = number
  description = "Backend Deployment replicas. Use 1 on a shared single-node EC2."
  default     = 1
}

variable "frontend_replicas" {
  type        = number
  description = "Frontend Deployment replicas."
  default     = 1
}

variable "enable_hpa" {
  type        = bool
  description = "Enable HorizontalPodAutoscaler (optional on small k3s nodes)."
  default     = false
}

variable "ingress_class_name" {
  type        = string
  description = "Ingress class on the existing k3s cluster (Traefik or nginx)."
  default     = "traefik"
}

variable "ingress_mode" {
  type        = string
  description = "subdomain = separate host; path_prefix = share host with existing app under /oes."
  default     = "subdomain"
  validation {
    condition     = contains(["subdomain", "path_prefix"], var.ingress_mode)
    error_message = "ingress_mode must be subdomain or path_prefix."
  }
}

variable "ingress_host" {
  type        = string
  description = "Ingress host. For subdomain mode use forest.yourdomain.com. For path_prefix use the same host as the existing app."
  default     = "oescanada.hremsoftconsulting.ca"
}

variable "ingress_path_prefix" {
  type        = string
  description = "URL prefix when ingress_mode is path_prefix."
  default     = "/oes"
}

variable "cors_origins" {
  type        = string
  description = "JSON array string of allowed CORS origins."
  default     = "[\"http://localhost:8080\"]"
}

variable "claude_model" {
  type    = string
  default = "claude-3-5-sonnet-latest"
}

variable "oes_question_base_url" {
  type    = string
  default = "https://applications.oes.com.ng/OESWebApp/"
}

# Secrets — pass via TF_VAR_* or terraform.tfvars (never commit real values).
variable "mysql_password" {
  type      = string
  sensitive = true
  default   = "oes_password"
}

variable "mysql_root_password" {
  type      = string
  sensitive = true
  default   = "root_password"
}

variable "neo4j_password" {
  type      = string
  sensitive = true
  default   = "oes_password"
}

variable "anthropic_api_key" {
  type      = string
  sensitive = true
  default   = ""
}

variable "stripe_secret_key" {
  type        = string
  sensitive   = true
  description = "Stripe secret key for subscription checkout."
  default     = ""
}

variable "stripe_publishable_key" {
  type        = string
  sensitive   = true
  description = "Stripe publishable key exposed to the frontend billing config."
  default     = ""
}

variable "stripe_webhook_secret" {
  type        = string
  sensitive   = true
  description = "Stripe webhook signing secret for /api/v1/billing/webhook."
  default     = ""
}

variable "stripe_currency" {
  type    = string
  default = "cad"
}

variable "mysql_storage_gi" {
  type    = number
  default = 10
}

variable "neo4j_storage_gi" {
  type    = number
  default = 10
}

variable "redis_storage_gi" {
  type    = number
  default = 2
}

variable "qdrant_storage_gi" {
  type    = number
  default = 5
}

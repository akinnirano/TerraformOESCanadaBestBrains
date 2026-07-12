output "namespace" {
  description = "Kubernetes namespace for the OES game stack."
  value       = kubernetes_namespace_v1.oes.metadata[0].name
}

output "ingress_host" {
  description = "Hostname configured on the Ingress."
  value       = var.ingress_host
}

output "ingress_mode" {
  description = "Ingress routing mode (subdomain or path_prefix)."
  value       = var.ingress_mode
}

output "application_url" {
  description = "Suggested browser URL after DNS/hosts configuration."
  value = var.ingress_mode == "path_prefix" ? (
    var.ec2_public_ip != "" ? "http://${var.ec2_public_ip}${var.ingress_path_prefix}" : "http://${var.ingress_host}${var.ingress_path_prefix}"
  ) : (
    var.ec2_public_ip != "" ? "http://${var.ingress_host}" : "http://${var.ingress_host}"
  )
}

output "api_health_url" {
  description = "Backend health check URL through ingress."
  value = var.ingress_mode == "path_prefix" ? (
    "http://${var.ingress_host}${var.ingress_path_prefix}/health"
  ) : "http://${var.ingress_host}/health"
}

output "kubectl_status_command" {
  description = "Command to verify deployment on the k3s cluster."
  value       = "kubectl -n ${kubernetes_namespace_v1.oes.metadata[0].name} get pods,svc,ingress"
}

output "services" {
  description = "In-cluster service DNS names."
  value = {
    backend  = "backend.${kubernetes_namespace_v1.oes.metadata[0].name}.svc.cluster.local:8000"
    frontend = "frontend.${kubernetes_namespace_v1.oes.metadata[0].name}.svc.cluster.local:80"
    mysql    = "mysql.${kubernetes_namespace_v1.oes.metadata[0].name}.svc.cluster.local:3306"
    neo4j    = "neo4j.${kubernetes_namespace_v1.oes.metadata[0].name}.svc.cluster.local:7687"
    redis    = "redis.${kubernetes_namespace_v1.oes.metadata[0].name}.svc.cluster.local:6379"
    qdrant   = "qdrant.${kubernetes_namespace_v1.oes.metadata[0].name}.svc.cluster.local:6333"
  }
}

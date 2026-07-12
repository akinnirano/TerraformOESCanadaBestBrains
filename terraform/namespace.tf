locals {
  namespace = var.namespace
  labels = {
    "app.kubernetes.io/name"       = "oescanada-education-forest"
    "app.kubernetes.io/managed-by" = "terraform"
    "app.kubernetes.io/part-of"    = "oes"
  }
  api_path_prefix = var.ingress_mode == "path_prefix" ? "${trim(var.ingress_path_prefix, "/")}/api" : "/api"
  vite_api_url    = var.ingress_mode == "path_prefix" ? "/${trim(var.ingress_path_prefix, "/")}/api/v1" : "/api/v1"
  cors_origins = var.ec2_public_ip != "" ? replace(
    var.cors_origins,
    "localhost:8080",
    "${var.ec2_public_ip}"
  ) : var.cors_origins
  stripe_success_url = var.ingress_mode == "path_prefix" ? "https://${var.ingress_host}${var.ingress_path_prefix}/?payment=success" : "https://${var.ingress_host}/?payment=success"
  stripe_cancel_url  = var.ingress_mode == "path_prefix" ? "https://${var.ingress_host}${var.ingress_path_prefix}/?payment=cancelled" : "https://${var.ingress_host}/?payment=cancelled"
}

resource "kubernetes_namespace_v1" "oes" {
  metadata {
    name = local.namespace
    labels = merge(local.labels, {
      "environment" = "k3s-ec2"
    })
  }
}

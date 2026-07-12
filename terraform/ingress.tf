locals {
  ingress_annotations = {
    "traefik.ingress.kubernetes.io/router.entrypoints" = "web,websecure"
  }

  ingress_paths_subdomain = [
    { path = "/api",     path_type = "Prefix", service = "backend",  port = 8000 },
    { path = "/health",  path_type = "Prefix", service = "backend",  port = 8000 },
    { path = "/",        path_type = "Prefix", service = "frontend", port = 80 },
  ]

  ingress_paths_prefix = [
    { path = "${var.ingress_path_prefix}/api",    path_type = "Prefix", service = "backend",  port = 8000 },
    { path = "${var.ingress_path_prefix}/health", path_type = "Prefix", service = "backend",  port = 8000 },
    { path = var.ingress_path_prefix,             path_type = "Prefix", service = "frontend", port = 80 },
  ]

  ingress_paths = var.ingress_mode == "path_prefix" ? local.ingress_paths_prefix : local.ingress_paths_subdomain
}

resource "kubernetes_ingress_v1" "oesgame" {
  metadata {
    name      = "oesgame-ingress"
    namespace = kubernetes_namespace_v1.oes.metadata[0].name
    labels    = local.labels
    annotations = merge(local.ingress_annotations, {
      "kubernetes.io/ingress.class" = var.ingress_class_name
    })
  }

  spec {
    ingress_class_name = var.ingress_class_name

    rule {
      host = var.ingress_mode == "subdomain" ? var.ingress_host : var.ingress_host

      dynamic "http" {
        for_each = [1]
        content {
          dynamic "path" {
            for_each = local.ingress_paths
            content {
              path      = path.value.path
              path_type = path.value.path_type
              backend {
                service {
                  name = path.value.service
                  port {
                    number = path.value.port
                  }
                }
              }
            }
          }
        }
      }
    }
  }

  depends_on = [
    kubernetes_deployment_v1.backend,
    kubernetes_deployment_v1.frontend,
  ]
}

resource "kubernetes_horizontal_pod_autoscaler_v2" "backend" {
  count = var.enable_hpa ? 1 : 0

  metadata {
    name      = "backend-hpa"
    namespace = kubernetes_namespace_v1.oes.metadata[0].name
    labels    = local.labels
  }

  spec {
    scale_target_ref {
      api_version = "apps/v1"
      kind        = "Deployment"
      name        = kubernetes_deployment_v1.backend.metadata[0].name
    }
    min_replicas = var.backend_replicas
    max_replicas = var.backend_replicas + 3
    metric {
      type = "Resource"
      resource {
        name = "cpu"
        target {
          type                = "Utilization"
          average_utilization = 70
        }
      }
    }
  }
}

resource "kubernetes_horizontal_pod_autoscaler_v2" "frontend" {
  count = var.enable_hpa ? 1 : 0

  metadata {
    name      = "frontend-hpa"
    namespace = kubernetes_namespace_v1.oes.metadata[0].name
    labels    = local.labels
  }

  spec {
    scale_target_ref {
      api_version = "apps/v1"
      kind        = "Deployment"
      name        = kubernetes_deployment_v1.frontend.metadata[0].name
    }
    min_replicas = var.frontend_replicas
    max_replicas = var.frontend_replicas + 2
    metric {
      type = "Resource"
      resource {
        name = "cpu"
        target {
          type                = "Utilization"
          average_utilization = 70
        }
      }
    }
  }
}

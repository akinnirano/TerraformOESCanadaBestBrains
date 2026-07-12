resource "kubernetes_service_v1" "backend" {
  metadata {
    name      = "backend"
    namespace = kubernetes_namespace_v1.oes.metadata[0].name
    labels    = local.labels
  }
  spec {
    selector = { app = "backend" }
    port {
      name        = "http"
      port        = 8000
      target_port = 8000
    }
  }
}

resource "kubernetes_deployment_v1" "backend" {
  metadata {
    name      = "backend"
    namespace = kubernetes_namespace_v1.oes.metadata[0].name
    labels    = local.labels
  }
  spec {
    replicas = var.backend_replicas
    selector { match_labels = { app = "backend" } }
    template {
      metadata { labels = { app = "backend" } }
      spec {
        dynamic "image_pull_secrets" {
          for_each = var.image_pull_secret_name != "" ? [var.image_pull_secret_name] : []
          content {
            name = image_pull_secrets.value
          }
        }
        container {
          name              = "backend"
          image             = var.backend_image
          image_pull_policy = var.image_pull_policy
          port { container_port = 8000 }

          env {
            name = "MYSQL_PASSWORD"
            value_from {
              secret_key_ref {
                name = kubernetes_secret_v1.oes_secrets.metadata[0].name
                key  = "MYSQL_PASSWORD"
              }
            }
          }
          env {
            name  = "MYSQL_URL"
            value = "mysql+pymysql://oes:${var.mysql_password}@mysql:3306/oescanada"
          }
          env {
            name = "NEO4J_URI"
            value = "bolt://neo4j:7687"
          }
          env {
            name = "NEO4J_PASSWORD"
            value_from {
              secret_key_ref {
                name = kubernetes_secret_v1.oes_secrets.metadata[0].name
                key  = "NEO4J_PASSWORD"
              }
            }
          }
          env {
            name = "ANTHROPIC_API_KEY"
            value_from {
              secret_key_ref {
                name = kubernetes_secret_v1.oes_secrets.metadata[0].name
                key  = "ANTHROPIC_API_KEY"
              }
            }
          }
          env {
            name = "STRIPE_SECRET_KEY"
            value_from {
              secret_key_ref {
                name = kubernetes_secret_v1.oes_secrets.metadata[0].name
                key  = "STRIPE_SECRET_KEY"
              }
            }
          }
          env {
            name = "STRIPE_PUBLISHABLE_KEY"
            value_from {
              secret_key_ref {
                name = kubernetes_secret_v1.oes_secrets.metadata[0].name
                key  = "STRIPE_PUBLISHABLE_KEY"
              }
            }
          }
          env {
            name = "STRIPE_WEBHOOK_SECRET"
            value_from {
              secret_key_ref {
                name = kubernetes_secret_v1.oes_secrets.metadata[0].name
                key  = "STRIPE_WEBHOOK_SECRET"
              }
            }
          }
          env {
            name = "QDRANT_URL"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map_v1.oes_config.metadata[0].name
                key  = "QDRANT_URL"
              }
            }
          }

          dynamic "env" {
            for_each = {
              MYSQL_POOL_SIZE            = "MYSQL_POOL_SIZE"
              MYSQL_MAX_OVERFLOW         = "MYSQL_MAX_OVERFLOW"
              MYSQL_POOL_RECYCLE_SECONDS = "MYSQL_POOL_RECYCLE_SECONDS"
              NEO4J_USER                 = "NEO4J_USER"
              CLAUDE_MODEL               = "CLAUDE_MODEL"
              OES_QUESTION_BASE_URL      = "OES_QUESTION_BASE_URL"
              CORS_ORIGINS               = "CORS_ORIGINS"
              REDIS_URL                  = "REDIS_URL"
              CACHE_TTL_SECONDS          = "CACHE_TTL_SECONDS"
              RATE_LIMIT_REQUESTS        = "RATE_LIMIT_REQUESTS"
              RATE_LIMIT_WINDOW_SECONDS  = "RATE_LIMIT_WINDOW_SECONDS"
              STRIPE_CURRENCY            = "STRIPE_CURRENCY"
              STRIPE_SUCCESS_URL         = "STRIPE_SUCCESS_URL"
              STRIPE_CANCEL_URL          = "STRIPE_CANCEL_URL"
            }
            content {
              name = env.key
              value_from {
                config_map_key_ref {
                  name = kubernetes_config_map_v1.oes_config.metadata[0].name
                  key  = env.value
                }
              }
            }
          }

          readiness_probe {
            http_get {
              path = "/health"
              port = 8000
            }
            initial_delay_seconds = 25
            period_seconds        = 10
          }
          liveness_probe {
            http_get {
              path = "/health"
              port = 8000
            }
            initial_delay_seconds = 45
            period_seconds        = 20
          }
          resources {
            requests = { cpu = "250m", memory = "512Mi" }
            limits   = { cpu = "1", memory = "1Gi" }
          }
        }
      }
    }
  }
  depends_on = [
    kubernetes_stateful_set_v1.mysql,
    kubernetes_stateful_set_v1.redis,
    kubernetes_stateful_set_v1.neo4j,
    kubernetes_stateful_set_v1.qdrant,
  ]
}

resource "kubernetes_service_v1" "frontend" {
  metadata {
    name      = "frontend"
    namespace = kubernetes_namespace_v1.oes.metadata[0].name
    labels    = local.labels
  }
  spec {
    selector = { app = "frontend" }
    port {
      name        = "http"
      port        = 80
      target_port = 80
    }
  }
}

resource "kubernetes_deployment_v1" "frontend" {
  metadata {
    name      = "frontend"
    namespace = kubernetes_namespace_v1.oes.metadata[0].name
    labels    = local.labels
  }
  spec {
    replicas = var.frontend_replicas
    selector { match_labels = { app = "frontend" } }
    template {
      metadata { labels = { app = "frontend" } }
      spec {
        dynamic "image_pull_secrets" {
          for_each = var.image_pull_secret_name != "" ? [var.image_pull_secret_name] : []
          content {
            name = image_pull_secrets.value
          }
        }
        container {
          name              = "frontend"
          image             = var.frontend_image
          image_pull_policy = var.image_pull_policy
          port { container_port = 80 }
          readiness_probe {
            http_get {
              path = "/"
              port = 80
            }
            initial_delay_seconds = 10
            period_seconds        = 10
          }
          liveness_probe {
            http_get {
              path = "/"
              port = 80
            }
            initial_delay_seconds = 30
            period_seconds        = 20
          }
          resources {
            requests = { cpu = "100m", memory = "128Mi" }
            limits   = { cpu = "500m", memory = "256Mi" }
          }
        }
      }
    }
  }
  depends_on = [kubernetes_deployment_v1.backend]
}

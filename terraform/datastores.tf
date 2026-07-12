resource "kubernetes_service_v1" "mysql" {
  metadata {
    name      = "mysql"
    namespace = kubernetes_namespace_v1.oes.metadata[0].name
    labels    = local.labels
  }
  spec {
    selector = { app = "mysql" }
    port {
      name        = "mysql"
      port        = 3306
      target_port = 3306
    }
  }
}

resource "kubernetes_stateful_set_v1" "mysql" {
  metadata {
    name      = "mysql"
    namespace = kubernetes_namespace_v1.oes.metadata[0].name
    labels    = local.labels
  }
  spec {
    service_name = kubernetes_service_v1.mysql.metadata[0].name
    replicas     = 1
    selector { match_labels = { app = "mysql" } }
    template {
      metadata { labels = { app = "mysql" } }
      spec {
        container {
          name  = "mysql"
          image = "mysql:8.4"
          port { container_port = 3306 }
          env {
            name = "MYSQL_DATABASE"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map_v1.oes_config.metadata[0].name
                key  = "MYSQL_DATABASE"
              }
            }
          }
          env {
            name = "MYSQL_USER"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map_v1.oes_config.metadata[0].name
                key  = "MYSQL_USER"
              }
            }
          }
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
            name = "MYSQL_ROOT_PASSWORD"
            value_from {
              secret_key_ref {
                name = kubernetes_secret_v1.oes_secrets.metadata[0].name
                key  = "MYSQL_ROOT_PASSWORD"
              }
            }
          }
          readiness_probe {
            exec { command = ["mysqladmin", "ping", "-h", "127.0.0.1"] }
            initial_delay_seconds = 20
            period_seconds        = 10
          }
          resources {
            requests = { cpu = "250m", memory = "512Mi" }
            limits   = { cpu = "1", memory = "1Gi" }
          }
          volume_mount {
            name       = "mysql-data"
            mount_path = "/var/lib/mysql"
          }
        }
      }
    }
    volume_claim_template {
      metadata { name = "mysql-data" }
      spec {
        access_modes = ["ReadWriteOnce"]
        storage_class_name = var.storage_class
        resources { requests = { storage = "${var.mysql_storage_gi}Gi" } }
      }
    }
  }
}

resource "kubernetes_service_v1" "redis" {
  metadata {
    name      = "redis"
    namespace = kubernetes_namespace_v1.oes.metadata[0].name
    labels    = local.labels
  }
  spec {
    selector = { app = "redis" }
    port {
      name        = "redis"
      port        = 6379
      target_port = 6379
    }
  }
}

resource "kubernetes_stateful_set_v1" "redis" {
  metadata {
    name      = "redis"
    namespace = kubernetes_namespace_v1.oes.metadata[0].name
    labels    = local.labels
  }
  spec {
    service_name = kubernetes_service_v1.redis.metadata[0].name
    replicas     = 1
    selector { match_labels = { app = "redis" } }
    template {
      metadata { labels = { app = "redis" } }
      spec {
        container {
          name    = "redis"
          image   = "redis:7-alpine"
          command = ["redis-server", "--appendonly", "yes"]
          port { container_port = 6379 }
          readiness_probe {
            exec { command = ["redis-cli", "ping"] }
            initial_delay_seconds = 10
            period_seconds        = 10
          }
          resources {
            requests = { cpu = "100m", memory = "128Mi" }
            limits   = { cpu = "500m", memory = "256Mi" }
          }
          volume_mount {
            name       = "redis-data"
            mount_path = "/data"
          }
        }
      }
    }
    volume_claim_template {
      metadata { name = "redis-data" }
      spec {
        access_modes = ["ReadWriteOnce"]
        storage_class_name = var.storage_class
        resources { requests = { storage = "${var.redis_storage_gi}Gi" } }
      }
    }
  }
}

resource "kubernetes_service_v1" "neo4j" {
  metadata {
    name      = "neo4j"
    namespace = kubernetes_namespace_v1.oes.metadata[0].name
    labels    = local.labels
  }
  spec {
    selector = { app = "neo4j" }
    port {
      name        = "http"
      port        = 7474
      target_port = 7474
    }
    port {
      name        = "bolt"
      port        = 7687
      target_port = 7687
    }
  }
}

resource "kubernetes_stateful_set_v1" "neo4j" {
  metadata {
    name      = "neo4j"
    namespace = kubernetes_namespace_v1.oes.metadata[0].name
    labels    = local.labels
  }
  spec {
    service_name = kubernetes_service_v1.neo4j.metadata[0].name
    replicas     = 1
    selector { match_labels = { app = "neo4j" } }
    template {
      metadata { labels = { app = "neo4j" } }
      spec {
        container {
          name  = "neo4j"
          image = "neo4j:5"
          port { container_port = 7474 }
          port { container_port = 7687 }
          env {
            name = "NEO4J_AUTH"
            value_from {
              secret_key_ref {
                name = kubernetes_secret_v1.oes_secrets.metadata[0].name
                key  = "NEO4J_AUTH"
              }
            }
          }
          env {
            name  = "NEO4J_PLUGINS"
            value = "[\"apoc\"]"
          }
          env {
            name  = "NEO4J_dbms_security_procedures_unrestricted"
            value = "apoc.*"
          }
          readiness_probe {
            http_get {
              path = "/"
              port = 7474
            }
            initial_delay_seconds = 30
            period_seconds        = 10
          }
          resources {
            requests = { cpu = "500m", memory = "1Gi" }
            limits   = { cpu = "2", memory = "2Gi" }
          }
          volume_mount {
            name       = "neo4j-data"
            mount_path = "/data"
          }
        }
      }
    }
    volume_claim_template {
      metadata { name = "neo4j-data" }
      spec {
        access_modes = ["ReadWriteOnce"]
        storage_class_name = var.storage_class
        resources { requests = { storage = "${var.neo4j_storage_gi}Gi" } }
      }
    }
  }
}

resource "kubernetes_service_v1" "qdrant" {
  metadata {
    name      = "qdrant"
    namespace = kubernetes_namespace_v1.oes.metadata[0].name
    labels    = local.labels
  }
  spec {
    selector = { app = "qdrant" }
    port {
      name        = "http"
      port        = 6333
      target_port = 6333
    }
  }
}

resource "kubernetes_stateful_set_v1" "qdrant" {
  metadata {
    name      = "qdrant"
    namespace = kubernetes_namespace_v1.oes.metadata[0].name
    labels    = local.labels
  }
  spec {
    service_name = kubernetes_service_v1.qdrant.metadata[0].name
    replicas     = 1
    selector { match_labels = { app = "qdrant" } }
    template {
      metadata { labels = { app = "qdrant" } }
      spec {
        container {
          name  = "qdrant"
          image = "qdrant/qdrant:v1.12.5"
          port { container_port = 6333 }
          readiness_probe {
            http_get {
              path = "/"
              port = 6333
            }
            initial_delay_seconds = 15
            period_seconds        = 10
          }
          resources {
            requests = { cpu = "200m", memory = "512Mi" }
            limits   = { cpu = "1", memory = "1Gi" }
          }
          volume_mount {
            name       = "qdrant-data"
            mount_path = "/qdrant/storage"
          }
        }
      }
    }
    volume_claim_template {
      metadata { name = "qdrant-data" }
      spec {
        access_modes = ["ReadWriteOnce"]
        storage_class_name = var.storage_class
        resources { requests = { storage = "${var.qdrant_storage_gi}Gi" } }
      }
    }
  }
}

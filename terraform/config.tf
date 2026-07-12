resource "kubernetes_config_map_v1" "oes_config" {
  metadata {
    name      = "oes-config"
    namespace = kubernetes_namespace_v1.oes.metadata[0].name
    labels    = local.labels
  }

  data = {
    CLAUDE_MODEL                = var.claude_model
    OES_QUESTION_BASE_URL       = var.oes_question_base_url
    MYSQL_DATABASE              = "oescanada"
    MYSQL_USER                  = "oes"
    NEO4J_USER                  = "neo4j"
    CORS_ORIGINS                = local.cors_origins
    MYSQL_POOL_SIZE             = "10"
    MYSQL_MAX_OVERFLOW          = "20"
    MYSQL_POOL_RECYCLE_SECONDS  = "280"
    REDIS_URL                   = "redis://redis:6379/0"
    QDRANT_URL                  = "http://qdrant:6333"
    CACHE_TTL_SECONDS           = "300"
    RATE_LIMIT_REQUESTS         = "120"
    RATE_LIMIT_WINDOW_SECONDS   = "60"
    UNITY_WEBGL_URL             = var.ingress_mode == "path_prefix" ? "${var.ingress_path_prefix}/unity/index.html" : "/unity/index.html"
    VITE_API_URL                = local.vite_api_url
    STRIPE_CURRENCY             = var.stripe_currency
    STRIPE_SUCCESS_URL          = local.stripe_success_url
    STRIPE_CANCEL_URL           = local.stripe_cancel_url
  }
}

resource "kubernetes_secret_v1" "oes_secrets" {
  metadata {
    name      = "oes-secrets"
    namespace = kubernetes_namespace_v1.oes.metadata[0].name
    labels    = local.labels
  }

  type = "Opaque"

  data = {
    MYSQL_PASSWORD      = base64encode(var.mysql_password)
    MYSQL_ROOT_PASSWORD = base64encode(var.mysql_root_password)
    NEO4J_PASSWORD      = base64encode(var.neo4j_password)
    NEO4J_AUTH          = base64encode("neo4j/${var.neo4j_password}")
    ANTHROPIC_API_KEY   = base64encode(var.anthropic_api_key)
    STRIPE_SECRET_KEY       = base64encode(var.stripe_secret_key)
    STRIPE_PUBLISHABLE_KEY  = base64encode(var.stripe_publishable_key)
    STRIPE_WEBHOOK_SECRET   = base64encode(var.stripe_webhook_secret)
  }
}

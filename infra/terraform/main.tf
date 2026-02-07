locals {
  prefix = "doc-intel-${var.environment}"

  required_apis = [
    "run.googleapis.com",
    "artifactregistry.googleapis.com",
    "aiplatform.googleapis.com",
    "bigquery.googleapis.com",
    "pubsub.googleapis.com",
    "storage.googleapis.com",
    "redis.googleapis.com",
    "documentai.googleapis.com",
    "eventarc.googleapis.com",
  ]

  vertex_shard_machine_compatible = (
    (var.vertex_shard_size == "SHARD_SIZE_SMALL" && contains(["e2-standard-2", "e2-standard-16", "e2-highmem-16"], var.vertex_deployed_index_machine_type)) ||
    (var.vertex_shard_size == "SHARD_SIZE_MEDIUM" && contains(["e2-standard-16", "e2-highmem-16"], var.vertex_deployed_index_machine_type)) ||
    (var.vertex_shard_size == "SHARD_SIZE_LARGE" && contains(["e2-highmem-16"], var.vertex_deployed_index_machine_type))
  )
}

resource "google_project_service" "required" {
  for_each = toset(local.required_apis)
  project  = var.project_id
  service  = each.value

  disable_dependent_services = false
  disable_on_destroy         = false
}

resource "google_storage_bucket" "raw" {
  name                        = var.raw_bucket_name
  location                    = var.region
  uniform_bucket_level_access = true
  force_destroy               = false

  depends_on = [google_project_service.required]
}

resource "google_storage_bucket" "processed" {
  name                        = var.processed_bucket_name
  location                    = var.region
  uniform_bucket_level_access = true
  force_destroy               = false

  depends_on = [google_project_service.required]
}

resource "google_pubsub_topic" "ingest" {
  name       = "${local.prefix}-ingest-topic"
  depends_on = [google_project_service.required]
}

data "google_storage_project_service_account" "gcs" {
  project = var.project_id
}

resource "google_pubsub_topic_iam_member" "allow_gcs_publish" {
  count  = var.manage_iam_bindings ? 1 : 0
  topic  = google_pubsub_topic.ingest.name
  role   = "roles/pubsub.publisher"
  member = "serviceAccount:${data.google_storage_project_service_account.gcs.email_address}"
}

resource "google_storage_notification" "raw_finalized" {
  count          = var.manage_iam_bindings ? 1 : 0
  bucket         = google_storage_bucket.raw.name
  topic          = google_pubsub_topic.ingest.id
  payload_format = "JSON_API_V1"
  event_types    = ["OBJECT_FINALIZE"]

  depends_on = [google_pubsub_topic_iam_member.allow_gcs_publish]
}

resource "google_bigquery_dataset" "doc_intel" {
  dataset_id    = var.bigquery_dataset_id
  friendly_name = "Document Intelligence"
  location      = var.region

  depends_on = [google_project_service.required]
}

resource "google_bigquery_table" "documents" {
  dataset_id = google_bigquery_dataset.doc_intel.dataset_id
  table_id   = "documents"
  schema = jsonencode([
    { name = "document_id", type = "STRING", mode = "REQUIRED" },
    { name = "source_uri", type = "STRING", mode = "REQUIRED" },
    { name = "doc_type", type = "STRING", mode = "REQUIRED" },
    { name = "owner", type = "STRING", mode = "NULLABLE" },
    { name = "metadata", type = "JSON", mode = "NULLABLE" },
    { name = "rbac_tags", type = "JSON", mode = "NULLABLE" },
    { name = "created_at", type = "TIMESTAMP", mode = "REQUIRED" }
  ])
}

resource "google_bigquery_table" "chunks_metadata" {
  dataset_id = google_bigquery_dataset.doc_intel.dataset_id
  table_id   = "chunks_metadata"
  schema = jsonencode([
    { name = "chunk_id", type = "STRING", mode = "REQUIRED" },
    { name = "document_id", type = "STRING", mode = "REQUIRED" },
    { name = "source_uri", type = "STRING", mode = "REQUIRED" },
    { name = "text", type = "STRING", mode = "NULLABLE" },
    { name = "text_preview", type = "STRING", mode = "NULLABLE" },
    { name = "metadata_json", type = "STRING", mode = "NULLABLE" },
    { name = "rbac_tags_json", type = "STRING", mode = "NULLABLE" },
    { name = "embedding", type = "FLOAT", mode = "REPEATED" }
  ])
}

resource "google_bigquery_table" "query_logs" {
  dataset_id = google_bigquery_dataset.doc_intel.dataset_id
  table_id   = "query_logs"
  schema = jsonencode([
    { name = "query_id", type = "STRING", mode = "REQUIRED" },
    { name = "user_id", type = "STRING", mode = "REQUIRED" },
    { name = "role", type = "STRING", mode = "REQUIRED" },
    { name = "question", type = "STRING", mode = "REQUIRED" },
    { name = "answer", type = "STRING", mode = "REQUIRED" },
    { name = "citations", type = "JSON", mode = "NULLABLE" },
    { name = "confidence", type = "FLOAT", mode = "NULLABLE" },
    { name = "groundedness", type = "FLOAT", mode = "NULLABLE" },
    { name = "latency_ms", type = "INTEGER", mode = "NULLABLE" },
    { name = "cache_hit", type = "BOOLEAN", mode = "NULLABLE" },
    { name = "estimated_cost_usd", type = "FLOAT", mode = "NULLABLE" },
    { name = "created_at", type = "TIMESTAMP", mode = "REQUIRED" }
  ])
}

resource "google_bigquery_table" "feedback_events" {
  dataset_id = google_bigquery_dataset.doc_intel.dataset_id
  table_id   = "feedback_events"
  schema = jsonencode([
    { name = "feedback_id", type = "STRING", mode = "REQUIRED" },
    { name = "query_id", type = "STRING", mode = "REQUIRED" },
    { name = "user_id", type = "STRING", mode = "REQUIRED" },
    { name = "rating", type = "STRING", mode = "REQUIRED" },
    { name = "failure_reason", type = "STRING", mode = "NULLABLE" },
    { name = "comments", type = "STRING", mode = "NULLABLE" },
    { name = "created_at", type = "TIMESTAMP", mode = "REQUIRED" }
  ])
}

resource "google_redis_instance" "cache" {
  name               = "${local.prefix}-cache"
  tier               = var.redis_tier
  memory_size_gb     = var.redis_memory_size_gb
  region             = var.region
  authorized_network = "projects/${var.project_id}/global/networks/${var.network}"
  redis_version      = "REDIS_7_0"

  depends_on = [google_project_service.required]
}

resource "google_service_account" "api" {
  account_id   = "doc-intel-api-${var.environment}"
  display_name = "Document Intelligence API"
}

resource "google_service_account" "worker" {
  account_id   = "doc-intel-worker-${var.environment}"
  display_name = "Document Intelligence Worker"
}

resource "google_project_iam_member" "api_vertex_user" {
  count   = var.manage_iam_bindings ? 1 : 0
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.api.email}"
}

resource "google_project_iam_member" "api_bq_editor" {
  count   = var.manage_iam_bindings ? 1 : 0
  project = var.project_id
  role    = "roles/bigquery.dataEditor"
  member  = "serviceAccount:${google_service_account.api.email}"
}

resource "google_project_iam_member" "api_storage_viewer" {
  count   = var.manage_iam_bindings ? 1 : 0
  project = var.project_id
  role    = "roles/storage.objectViewer"
  member  = "serviceAccount:${google_service_account.api.email}"
}

resource "google_project_iam_member" "worker_storage_viewer" {
  count   = var.manage_iam_bindings ? 1 : 0
  project = var.project_id
  role    = "roles/storage.objectViewer"
  member  = "serviceAccount:${google_service_account.worker.email}"
}

resource "google_project_iam_member" "worker_docai_user" {
  count   = var.manage_iam_bindings ? 1 : 0
  project = var.project_id
  role    = "roles/documentai.apiUser"
  member  = "serviceAccount:${google_service_account.worker.email}"
}

resource "google_project_iam_member" "worker_vertex_user" {
  count   = var.manage_iam_bindings ? 1 : 0
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.worker.email}"
}

resource "google_project_iam_member" "worker_bq_editor" {
  count   = var.manage_iam_bindings ? 1 : 0
  project = var.project_id
  role    = "roles/bigquery.dataEditor"
  member  = "serviceAccount:${google_service_account.worker.email}"
}

resource "google_vertex_ai_index" "chunks" {
  provider     = google-beta
  region       = var.region
  display_name = var.vertex_index_display_name
  description  = "Document chunk embeddings index"

  metadata {
    contents_delta_uri = "gs://${google_storage_bucket.processed.name}/vector-index-deltas"

    config {
      dimensions                  = var.embedding_dimension
      approximate_neighbors_count = 150
      distance_measure_type       = "DOT_PRODUCT_DISTANCE"
      shard_size                  = var.vertex_shard_size

      algorithm_config {
        tree_ah_config {
          leaf_node_embedding_count   = 500
          leaf_nodes_to_search_percent = 7
        }
      }
    }
  }

  index_update_method = "STREAM_UPDATE"

  depends_on = [google_project_service.required]
}

resource "google_vertex_ai_index_endpoint" "chunks" {
  provider              = google-beta
  region                = var.region
  display_name          = var.vertex_endpoint_display_name
  description           = "Vector search endpoint"
  public_endpoint_enabled = false

  depends_on = [google_project_service.required]
}

resource "google_vertex_ai_index_endpoint_deployed_index" "chunks" {
  provider     = google-beta
  index_endpoint = google_vertex_ai_index_endpoint.chunks.id
  deployed_index_id = "docchunks${replace(var.environment, "-", "")}" 
  display_name = "doc-intel-chunks"
  index        = google_vertex_ai_index.chunks.id

  dedicated_resources {
    machine_spec {
      machine_type = var.vertex_deployed_index_machine_type
    }
    min_replica_count = 1
    max_replica_count = 2
  }

  lifecycle {
    precondition {
      condition     = local.vertex_shard_machine_compatible
      error_message = "Unsupported Vertex shard/machine combination. Supported: SHARD_SIZE_SMALL -> e2-standard-2|e2-standard-16|e2-highmem-16; SHARD_SIZE_MEDIUM -> e2-standard-16|e2-highmem-16; SHARD_SIZE_LARGE -> e2-highmem-16."
    }
  }
}

resource "google_cloud_run_v2_service" "api" {
  name     = "${local.prefix}-api"
  location = var.region
  ingress  = "INGRESS_TRAFFIC_ALL"
  deletion_protection = false

  template {
    service_account = google_service_account.api.email
    containers {
      image = var.api_image

      env {
        name  = "GOOGLE_CLOUD_PROJECT"
        value = var.project_id
      }
      env {
        name  = "GOOGLE_CLOUD_REGION"
        value = var.region
      }
      env {
        name  = "BIGQUERY_DATASET"
        value = google_bigquery_dataset.doc_intel.dataset_id
      }
      env {
        name  = "REDIS_URL"
        value = "redis://${google_redis_instance.cache.host}:6379/0"
      }
      env {
        name  = "VERTEX_VECTOR_INDEX_NAME"
        value = google_vertex_ai_index.chunks.id
      }
      env {
        name  = "VERTEX_VECTOR_INDEX_ENDPOINT_NAME"
        value = google_vertex_ai_index_endpoint.chunks.id
      }
      env {
        name  = "VERTEX_DEPLOYED_INDEX_ID"
        value = google_vertex_ai_index_endpoint_deployed_index.chunks.deployed_index_id
      }
      env {
        name  = "USE_MOCK_EMBEDDINGS"
        value = "false"
      }
      env {
        name  = "USE_MOCK_LLM"
        value = "false"
      }
      env {
        name  = "DOCUMENT_AI_LOCATION"
        value = var.document_ai_location
      }
      env {
        name  = "DOCUMENT_AI_PROCESSOR_ID"
        value = var.document_ai_processor_id
      }
      env {
        name  = "CORS_ALLOW_ORIGINS"
        value = "*"
      }
    }

    scaling {
      min_instance_count = 0
      max_instance_count = 10
    }
  }

  depends_on = [google_project_service.required]
}

resource "google_cloud_run_v2_service" "worker" {
  name     = "${local.prefix}-worker"
  location = var.region
  ingress  = "INGRESS_TRAFFIC_ALL"
  deletion_protection = false

  template {
    service_account = google_service_account.worker.email
    containers {
      image = var.api_image

      env {
        name  = "GOOGLE_CLOUD_PROJECT"
        value = var.project_id
      }
      env {
        name  = "GOOGLE_CLOUD_REGION"
        value = var.region
      }
      env {
        name  = "BIGQUERY_DATASET"
        value = google_bigquery_dataset.doc_intel.dataset_id
      }
      env {
        name  = "REDIS_URL"
        value = "redis://${google_redis_instance.cache.host}:6379/0"
      }
      env {
        name  = "VERTEX_VECTOR_INDEX_NAME"
        value = google_vertex_ai_index.chunks.id
      }
      env {
        name  = "VERTEX_VECTOR_INDEX_ENDPOINT_NAME"
        value = google_vertex_ai_index_endpoint.chunks.id
      }
      env {
        name  = "VERTEX_DEPLOYED_INDEX_ID"
        value = google_vertex_ai_index_endpoint_deployed_index.chunks.deployed_index_id
      }
      env {
        name  = "USE_MOCK_EMBEDDINGS"
        value = "false"
      }
      env {
        name  = "USE_MOCK_LLM"
        value = "false"
      }
      env {
        name  = "DOCUMENT_AI_LOCATION"
        value = var.document_ai_location
      }
      env {
        name  = "DOCUMENT_AI_PROCESSOR_ID"
        value = var.document_ai_processor_id
      }
      env {
        name  = "CORS_ALLOW_ORIGINS"
        value = "*"
      }
    }

    scaling {
      min_instance_count = 0
      max_instance_count = 10
    }
  }

  depends_on = [google_project_service.required]
}

resource "google_pubsub_subscription" "ingest_push" {
  name  = "${local.prefix}-ingest-push"
  topic = google_pubsub_topic.ingest.id

  push_config {
    push_endpoint = "${google_cloud_run_v2_service.worker.uri}/v1/events/gcs"
  }

  ack_deadline_seconds = 30
}

resource "google_cloud_run_v2_service" "frontend" {
  name     = "${local.prefix}-frontend"
  location = var.region
  ingress  = "INGRESS_TRAFFIC_ALL"
  deletion_protection = false

  template {
    containers {
      image = var.frontend_image
      env {
        name  = "NEXT_PUBLIC_API_BASE_URL"
        value = google_cloud_run_v2_service.api.uri
      }
    }

    scaling {
      min_instance_count = 0
      max_instance_count = 5
    }
  }

  depends_on = [google_project_service.required]
}

resource "google_cloud_run_v2_service_iam_member" "api_public" {
  count    = var.allow_unauthenticated_api ? 1 : 0
  name     = google_cloud_run_v2_service.api.name
  location = google_cloud_run_v2_service.api.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}

resource "google_cloud_run_v2_service_iam_member" "worker_public" {
  count    = var.allow_unauthenticated_worker ? 1 : 0
  name     = google_cloud_run_v2_service.worker.name
  location = google_cloud_run_v2_service.worker.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}

resource "google_cloud_run_v2_service_iam_member" "frontend_public" {
  count    = var.allow_unauthenticated_frontend ? 1 : 0
  name     = google_cloud_run_v2_service.frontend.name
  location = google_cloud_run_v2_service.frontend.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}

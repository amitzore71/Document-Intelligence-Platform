output "api_url" {
  value = google_cloud_run_v2_service.api.uri
}

output "worker_url" {
  value = google_cloud_run_v2_service.worker.uri
}

output "frontend_url" {
  value = google_cloud_run_v2_service.frontend.uri
}

output "vertex_index_name" {
  value = google_vertex_ai_index.chunks.id
}

output "vertex_index_endpoint_name" {
  value = google_vertex_ai_index_endpoint.chunks.id
}

output "vertex_deployed_index_id" {
  value = google_vertex_ai_index_endpoint_deployed_index.chunks.deployed_index_id
}

output "raw_bucket" {
  value = google_storage_bucket.raw.name
}

output "processed_bucket" {
  value = google_storage_bucket.processed.name
}

output "bigquery_dataset" {
  value = google_bigquery_dataset.doc_intel.dataset_id
}
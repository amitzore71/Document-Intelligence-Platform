variable "project_id" {
  type        = string
  description = "GCP project id"
}

variable "region" {
  type        = string
  description = "Primary region"
  default     = "us-central1"
}

variable "environment" {
  type        = string
  description = "Environment name"
  default     = "dev"
}

variable "api_image" {
  type        = string
  description = "Backend Cloud Run container image"
}

variable "frontend_image" {
  type        = string
  description = "Frontend Cloud Run container image"
}

variable "raw_bucket_name" {
  type        = string
  description = "Raw document bucket"
}

variable "processed_bucket_name" {
  type        = string
  description = "Processed artifacts bucket"
}

variable "bigquery_dataset_id" {
  type        = string
  description = "BigQuery dataset id"
  default     = "doc_intel"
}

variable "embedding_dimension" {
  type        = number
  description = "Embedding dimensions"
  default     = 768
}

variable "vertex_index_display_name" {
  type        = string
  description = "Display name for Vertex AI index"
  default     = "doc-intel-chunks"
}

variable "vertex_endpoint_display_name" {
  type        = string
  description = "Display name for Vertex AI index endpoint"
  default     = "doc-intel-endpoint"
}

variable "vertex_shard_size" {
  type        = string
  description = "Vertex Vector Search shard size"
  default     = "SHARD_SIZE_MEDIUM"

  validation {
    condition = contains([
      "SHARD_SIZE_SMALL",
      "SHARD_SIZE_MEDIUM",
      "SHARD_SIZE_LARGE"
    ], var.vertex_shard_size)
    error_message = "vertex_shard_size must be SHARD_SIZE_SMALL, SHARD_SIZE_MEDIUM, or SHARD_SIZE_LARGE."
  }
}

variable "vertex_deployed_index_machine_type" {
  type        = string
  description = "Machine type for deployed Vertex index"
  default     = "e2-standard-16"
}

variable "redis_memory_size_gb" {
  type        = number
  description = "Memorystore size"
  default     = 1
}

variable "redis_tier" {
  type        = string
  description = "Memorystore tier"
  default     = "BASIC"
}

variable "network" {
  type        = string
  description = "Authorized VPC for Redis"
  default     = "default"
}

variable "allow_unauthenticated_api" {
  type        = bool
  description = "Allow public invoker role for API"
  default     = true
}

variable "allow_unauthenticated_worker" {
  type        = bool
  description = "Allow public invoker role for worker webhook"
  default     = true
}

variable "allow_unauthenticated_frontend" {
  type        = bool
  description = "Allow public access to frontend"
  default     = true
}

variable "manage_iam_bindings" {
  type        = bool
  description = "Whether Terraform should create IAM bindings for project/topic roles"
  default     = true
}

variable "document_ai_location" {
  type        = string
  description = "Document AI processor location"
  default     = "us"
}

variable "document_ai_processor_id" {
  type        = string
  description = "Document AI processor ID"
  default     = ""
}

# Terraform Infrastructure

This provisions a GCP-first deployment for the document intelligence platform.

## Provisioned resources

- Cloud Run services: API, worker, frontend
- Vertex AI Vector Search: index + endpoint + deployed index
- BigQuery dataset/tables for metadata, logs, feedback
- GCS buckets for raw and processed documents
- Pub/Sub topic/subscription for ingestion triggers
- Memorystore Redis cache
- IAM bindings for runtime service accounts

## Usage

```bash
cd infra/terraform
terraform init
terraform plan -var-file=terraform.tfvars
terraform apply -var-file=terraform.tfvars
```

## Notes

- Vertex deployed index machine type must match shard size:
  - `SHARD_SIZE_SMALL`: `e2-standard-2`, `e2-standard-16`, or `e2-highmem-16`
  - `SHARD_SIZE_MEDIUM`: `e2-standard-16` or `e2-highmem-16`
  - `SHARD_SIZE_LARGE`: `e2-highmem-16`
- If your Terraform identity cannot update IAM policies, set `manage_iam_bindings = false`. This also skips the GCS -> Pub/Sub notification resource; have an admin apply IAM and notification setup separately.
- For production, disable public invokers and wire authenticated Pub/Sub push.
- If Redis uses private IP, add Serverless VPC connector for Cloud Run.

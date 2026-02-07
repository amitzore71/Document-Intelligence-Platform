# Enterprise Document Intelligence Platform (GCP-First)

End-to-end starter for document ingestion, retrieval-augmented generation (RAG), structured extraction, and GCP deployment.

## Tech Stack

- Backend: FastAPI (Python 3.11+)
- Frontend: Next.js 14 + TypeScript
- Data/AI: Vertex AI (Gemini + Embeddings + Vector Search), Document AI, BigQuery, Memorystore (Redis), Cloud Storage
- Infra: Terraform

## Repository Structure

- `backend/` API routes, services, tests, and Python config
- `frontend/` Next.js app for document Q&A and extraction workflows
- `infra/terraform/` infrastructure definitions
- `scripts/` local helper scripts (dev + ingestion smoke tests)
- `sample_docs/` sample input files for local testing

## Prerequisites

- Python 3.11+
- Node.js 18+
- Docker + Docker Compose
- Terraform (for infra deployment)
- GCP project + service account (for cloud mode)

## Quick Start (Docker)

```powershell
docker compose up --build
```

Services:

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8080`

## Terraform Deployment

```powershell
cd infra/terraform
copy terraform.tfvars.example terraform.tfvars
terraform init
terraform plan -var-file=terraform.tfvars
terraform apply -var-file=terraform.tfvars
```

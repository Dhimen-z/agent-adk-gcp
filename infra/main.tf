# Déploiement GCP : Artifact Registry, BigQuery, Secret Manager, Cloud Run.
# terraform init
# terraform apply -var="project_id=<projet>" -var="image=<region>-docker.pkg.dev/<projet>/agent/agent-adk-gcp:latest"

terraform {
  required_providers {
    google = { source = "hashicorp/google", version = "~> 6.0" }
  }
}

variable "project_id" { type = string }
variable "region" {
  type    = string
  default = "europe-west1"
}
variable "image" { type = string }

provider "google" {
  project = var.project_id
  region  = var.region
}

resource "google_project_service" "apis" {
  for_each = toset(["run.googleapis.com", "bigquery.googleapis.com", "secretmanager.googleapis.com", "artifactregistry.googleapis.com"])
  service  = each.value
}

resource "google_artifact_registry_repository" "agent" {
  repository_id = "agent"
  location      = var.region
  format        = "DOCKER"
  depends_on    = [google_project_service.apis]
}

resource "google_bigquery_dataset" "produits" {
  dataset_id = "produits"
  location   = "EU"
  depends_on = [google_project_service.apis]
}

resource "google_bigquery_table" "catalog" {
  dataset_id          = google_bigquery_dataset.produits.dataset_id
  table_id            = "catalog"
  deletion_protection = false
  schema              = file("${path.module}/catalog_schema.json")
}

resource "google_service_account" "agent" {
  account_id   = "agent-adk-gcp"
  display_name = "Agent ADK (Cloud Run)"
}

resource "google_bigquery_dataset_iam_member" "agent_editor" {
  dataset_id = google_bigquery_dataset.produits.dataset_id
  role       = "roles/bigquery.dataEditor"
  member     = "serviceAccount:${google_service_account.agent.email}"
}

resource "google_project_iam_member" "agent_jobs" {
  project = var.project_id
  role    = "roles/bigquery.jobUser"
  member  = "serviceAccount:${google_service_account.agent.email}"
}

locals {
  secrets = ["GOOGLE_API_KEY", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY"]
}

# Les valeurs se créent hors Terraform : gcloud secrets versions add <NOM> --data-file=-
resource "google_secret_manager_secret" "s" {
  for_each   = toset(local.secrets)
  secret_id  = each.value
  depends_on = [google_project_service.apis]
  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_iam_member" "access" {
  for_each  = google_secret_manager_secret.s
  secret_id = each.value.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.agent.email}"
}

resource "google_cloud_run_v2_service" "agent" {
  name       = "agent-adk-gcp"
  location   = var.region
  depends_on = [google_secret_manager_secret_iam_member.access]
  template {
    service_account = google_service_account.agent.email
    scaling {
      max_instance_count = 2
    }
    containers {
      image = var.image
      env {
        name  = "CATALOG_BACKEND"
        value = "bigquery"
      }
      env {
        name  = "GCP_PROJECT"
        value = var.project_id
      }
      dynamic "env" {
        for_each = google_secret_manager_secret.s
        content {
          name = env.key
          value_source {
            secret_key_ref {
              secret  = env.value.secret_id
              version = "latest"
            }
          }
        }
      }
    }
  }
}

output "url" { value = google_cloud_run_v2_service.agent.uri }

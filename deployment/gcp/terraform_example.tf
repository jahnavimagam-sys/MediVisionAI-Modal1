# GCP Infrastructure as Code for MedVision AI
terraform {
  required_version = ">= 1.5.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

variable "project_id" {
  type        = string
  description = "GCP Project ID"
  default     = "medvision-ai-prod"
}

variable "region" {
  type        = string
  description = "Primary GCP Region"
  default     = "us-central1"
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# Cloud Storage Bucket for Medical Radiographs
resource "google_storage_bucket" "xray_storage" {
  name          = "${var.project_id}-xrays"
  location      = var.region
  force_destroy = false
  uniform_bucket_level_access = true
}

# Cloud SQL PostgreSQL Instance
resource "google_sql_database_instance" "postgres" {
  name             = "medvision-postgres"
  database_version = "POSTGRES_15"
  region           = var.region

  settings {
    tier = "db-f1-micro"
    backup_configuration {
      enabled = true
    }
    ip_configuration {
      ipv4_enabled = true
    }
  }
}

resource "google_sql_database" "database" {
  name     = "medvision"
  instance = google_sql_database_instance.postgres.name
}

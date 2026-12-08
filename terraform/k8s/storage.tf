# Storage module: Object Storage bucket for data and model artifacts

terraform {
  required_providers {
    yc = {
      source  = "yandex-cloud/yc"
      version = "~> 0.98"
    }
  }
}

provider "yc" {
  service_account_key = var.service_account_key
  cloud_id            = var.cloud_id
  folder_id           = var.folder_id
}

variable "service_account_key" {
  type      = string
  sensitive = true
}

variable "cloud_id" {
  type = string
}

variable "folder_id" {
  type = string
}

resource "yc_object_storage_bucket" "credit_data" {
  bucket          = "credit-data"
  storage_class   = "STANDARD"
  folder_id       = var.folder_id
  hmac_enabled    = true
}

resource "yc_object_storage_bucket" "tfstate" {
  bucket          = "credit-scoring-tfstate"
  storage_class   = "STANDARD"
  folder_id       = var.folder_id
  hmac_enabled    = true
}

output "credit_data_bucket" {
  value = yc_object_storage_bucket.credit_data.bucket
}

output "tfstate_bucket" {
  value = yc_object_storage_bucket.tfstate.bucket
}

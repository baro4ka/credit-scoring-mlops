terraform {
  required_version = ">= 1.5"

  required_providers {
    yc = {
      source  = "yandex-cloud/yc"
      version = "~> 0.98"
    }
  }

  backend "s3" {
    bucket         = "credit-scoring-tfstate"
    key            = "network.tfstate"
    region         = "ru-central1"
    endpoint       = "https://storage.yandexcloud.net"
    access_key     = var.s3_access_key
    secret_key     = var.s3_secret_key
    force_path_style = true
  }
}

provider "yc" {
  service_account_key = var.service_account_key
  cloud_id            = var.cloud_id
  folder_id           = var.folder_id
}

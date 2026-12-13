terraform {
  required_version = ">= 1.5"

  required_providers {
    yandex = {
      source  = "yandex-cloud/yandex"
      version = "= 0.264.0"
    }
  }

  backend "s3" {
    # access_key/secret_key — из terraform.backend.hcl через -backend-config
    # (в backend-блоке var.* использовать нельзя)
    bucket         = "credit-scoring-tfstate"
    key            = "k8s.tfstate"
    region         = "ru-central1"
    endpoint       = "https://storage.yandexcloud.net"
    use_path_style              = true
    skip_region_validation      = true
    skip_credentials_validation = true
    skip_metadata_api_check     = true
    skip_requesting_account_id  = true
  }
}

provider "yandex" {
  # путь к sa-key.json (в .tfvars функции file() вызывать нельзя)
  service_account_key_file = "${path.module}/../network/sa-key.json"
  cloud_id                 = var.cloud_id
  folder_id                = var.folder_id
}

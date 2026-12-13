# Object Storage bucket для данных и артефактов модели
# (terraform{}/provider/variables — в main.tf того же модуля, дублировать нельзя)

# Бакет credit-scoring-tfstate НЕ создаётся Terraform: он нужен для S3-backend
# ДО terraform init (chicken-and-egg), поэтому создаётся вручную:
#   yc storage bucket create --name credit-scoring-tfstate

resource "yandex_storage_bucket" "credit_data" {
  bucket                = "credit-data"
  default_storage_class = "STANDARD"
  folder_id             = var.folder_id
}

output "credit_data_bucket" {
  value = yandex_storage_bucket.credit_data.bucket
}

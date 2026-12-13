variable "cloud_id" {
  type        = string
  description = "Yandex Cloud ID"
}

variable "folder_id" {
  type        = string
  description = "Yandex Cloud Folder ID"
}

variable "network_name" {
  type    = string
  default = "credit-scoring-vpc"
}

variable "subnets" {
  type = map(object({
    name = string
    zone = string
    cidr = string
  }))
  description = "Subnets for the VPC"
}

variable "whitelist_for_masters" {
  type        = list(string)
  description = "IP addresses allowed to access K8s master (port 443)"
}

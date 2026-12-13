resource "yandex_vpc_network" "main" {
  name       = var.network_name
  folder_id  = var.folder_id
  labels     = { project = "credit-scoring" }
}

resource "yandex_vpc_subnet" "app" {
  for_each    = { for s in local.subnet_array : s.name => s }
  name        = each.value.name
  zone        = each.value.zone
  network_id  = yandex_vpc_network.main.id
  v4_cidr_blocks = [each.value.cidr]
  labels      = { project = "credit-scoring" }
}

output "network_id" {
  value = yandex_vpc_network.main.id
}

output "subnet_ids" {
  value = { for s in local.subnet_array : s.name => yandex_vpc_subnet.app[s.name].id }
}

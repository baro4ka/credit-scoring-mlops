locals {
  subnet_array = flatten([
    for name, subnet in var.subnets : [
      {
        name = subnet.name
        zone = subnet.zone
        cidr = subnet.cidr
      }
    ]
  ])
}

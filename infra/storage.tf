# persistent data for prometheus and grafana (azure files)
resource "azurerm_storage_account" "monitoring" {
  name                            = "st${var.project}mon${random_string.suffix.result}"
  resource_group_name             = azurerm_resource_group.main.name
  location                        = azurerm_resource_group.main.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  account_kind                    = "StorageV2"
  min_tls_version                 = "TLS1_2"
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = true # container apps mount azure files with the account key
  tags                            = local.tags
}

locals {
  monitoring_shares = ["prometheus-data", "grafana-data"]
}

resource "azurerm_storage_share" "monitoring" {
  for_each           = toset(local.monitoring_shares)
  name               = each.key
  storage_account_id = azurerm_storage_account.monitoring.id
  quota              = 10 # GB
}

# makes each share available to the apps in the environment
resource "azurerm_container_app_environment_storage" "monitoring" {
  for_each                     = toset(local.monitoring_shares)
  name                         = each.key
  container_app_environment_id = azurerm_container_app_environment.main.id
  account_name                 = azurerm_storage_account.monitoring.name
  share_name                   = azurerm_storage_share.monitoring[each.key].name
  access_key                   = azurerm_storage_account.monitoring.primary_access_key
  access_mode                  = "ReadWrite"
}
# shared environment: the api, prometheus and grafana live here and can reach each other by app name
resource "azurerm_container_app_environment" "main" {
  name                       = "cae-${var.project}"
  resource_group_name        = azurerm_resource_group.main.name
  location                   = azurerm_resource_group.main.location
  log_analytics_workspace_id = azurerm_log_analytics_workspace.main.id
  tags                       = local.tags

  # which supports azure files mounts and service discovery between apps
  workload_profile {
    name                  = "Consumption"
    workload_profile_type = "Consumption"
  }
}
resource "azurerm_container_app" "prometheus" {
  name                         = "ca-${var.project}-prometheus"
  container_app_environment_id = azurerm_container_app_environment.main.id
  resource_group_name          = azurerm_resource_group.main.name
  revision_mode                = "Single"
  workload_profile_name        = "Consumption"

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.apps.id]
  }

  registry {
    server   = azurerm_container_registry.main.login_server
    identity = azurerm_user_assigned_identity.apps.id
  }

  ingress {
    external_enabled = false
    target_port      = 9090
    transport        = "auto"

    traffic_weight {
      percentage      = 100
      latest_revision = true
    }
  }

  template {
    min_replicas = 1
    max_replicas = 1

    volume {
      name          = "prometheus-data"
      storage_type  = "AzureFile"
      storage_name  = azurerm_container_app_environment_storage.monitoring["prometheus-data"].name
      mount_options = "uid=65534,gid=65534,dir_mode=0777,file_mode=0777"
    }

    container {
      name   = "prometheus"
      image  = "${azurerm_container_registry.main.login_server}/life-expectancy-prometheus:1.0.0"
      cpu    = 0.5
      memory = "1Gi"

      volume_mounts {
        name = "prometheus-data"
        path = "/prometheus"
      }

      startup_probe {
        transport = "HTTP"
        port      = 9090
        path      = "/-/healthy"
      }

      readiness_probe {
        transport = "HTTP"
        port      = 9090
        path      = "/-/ready"
      }

      liveness_probe {
        transport = "HTTP"
        port      = 9090
        path      = "/-/healthy"
      }
    }
  }

  tags = local.tags
}

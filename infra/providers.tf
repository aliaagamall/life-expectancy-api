terraform {
  required_version = ">= 1.6"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }

  backend "azurerm" {
    resource_group_name  = "rg-lifeexp-tfstate"
    storage_account_name = "stlifeexptf9371be"
    container_name       = "tfstate"
    key                  = "life-expectancy.tfstate"
    use_azuread_auth     = true
  }
}

provider "azurerm" {
  features {}

  subscription_id = var.subscription_id

  # the required providers were registered manually with az
  resource_provider_registrations = "none"
}
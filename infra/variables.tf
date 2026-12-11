variable "subscription_id" {
  type        = string
  description = "Azure subscription ID"
}

variable "location" {
  type        = string
  description = "Azure region (must be allowed by the subscription's region policy)"
  default     = "germanywestcentral"

  validation {
    condition     = contains(["spaincentral", "austriaeast", "italynorth", "germanywestcentral", "uaenorth"], var.location)
    error_message = "This subscription only allows: spaincentral, austriaeast, italynorth, germanywestcentral, uaenorth."
  }
}

variable "project" {
  type        = string
  description = "Short name used as a prefix for resource names"
  default     = "lifeexp"
}
variable "prefix" {
  description = "Prefix for every resource name."
  type        = string
  default     = "multiservice"
}

variable "location" {
  description = "Azure region."
  type        = string
  default     = "eastus"
}

variable "kubernetes_version" {
  description = "AKS version. null lets Azure pick the default."
  type        = string
  default     = null
}

variable "node_count" {
  description = "System node pool size."
  type        = number
  default     = 2
}

variable "node_size" {
  description = "VM size for the system node pool."
  type        = string
  default     = "Standard_B2s"
}

variable "acr_sku" {
  description = "Azure Container Registry SKU."
  type        = string
  default     = "Basic"
}

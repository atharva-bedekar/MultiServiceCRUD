output "resource_group" {
  description = "Resource group holding the cluster and registry."
  value       = azurerm_resource_group.this.name
}

output "cluster_name" {
  description = "AKS cluster name."
  value       = azurerm_kubernetes_cluster.this.name
}

output "acr_login_server" {
  description = "Registry host to push images to and set as image.registry in Helm."
  value       = azurerm_container_registry.this.login_server
}

output "kubeconfig_command" {
  description = "Run this to point kubectl/helm at the new cluster."
  value       = "az aks get-credentials --resource-group ${azurerm_resource_group.this.name} --name ${azurerm_kubernetes_cluster.this.name}"
}

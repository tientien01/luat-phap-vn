// SPEC §8.3: the React SPA on Azure Static Web Apps (Free). Its own module so
// it deploys without the stack's secure parameters (infra/README.md part H).
param location string
param tags object

@description('User-assigned identity GitHub Actions deploys with (app.bicep).')
param deployerName string = 'id-luatgt-deploy'

resource swa 'Microsoft.Web/staticSites@2024-04-01' = {
  name: 'swa-luatgt'
  location: location
  tags: tags
  sku: { name: 'Free', tier: 'Free' }
  properties: {
    // deployed by deploy-web.yml (SWA CLI), not a Git link: no repo token in Azure
    allowConfigFileUpdates: true
  }
}

resource deployer 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' existing = {
  name: deployerName
}

var contributor = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'b24988ac-6180-42a0-ab88-20f7382dd24c')

// deploy-web.yml reads this site's deployment token; nothing else
resource deployerOnSwa 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(swa.id, deployer.id, contributor)
  scope: swa
  properties: {
    roleDefinitionId: contributor
    principalId: deployer.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

output webUrl string = 'https://${swa.properties.defaultHostname}'
output staticSiteName string = swa.name

// SPEC §8.3–8.4 (docs/architecture/stack-deployment.md): the whole Azure stack.
// Subscription scope so the budget covers every service the credit pays for
// (Azure OpenAI lives outside this resource group). Deploy: infra/README.md.
targetScope = 'subscription'

@description('Region for every resource (SPEC §8.3 fallback: the student policy blocks Southeast Asia).')
param location string = 'eastasia'

@description('Resource group holding the stack; `az group delete` removes it all.')
param resourceGroupName string = 'rg-luatgt-prod'

@description('Email for the $10 / $25 / $50 budget alerts. Passed at deploy time, never committed.')
param alertEmail string

@description('First day of the budget period (yyyy-MM-01).')
param budgetStartDate string = '${utcNow('yyyy-MM')}-01'

// GitHub's OIDC `sub` names owner and repo with their immutable ids
// (seen 2026-12-07, AADSTS700213 with the plain owner/name): a renamed or
// re-created repo of the same name cannot reuse this trust.
@description('GitHub repository allowed to deploy through OIDC, as the token\'s sub names it (owner@id/name@id).')
param githubRepo string = 'tientien01@166643267/luat-phap-vn@1476392730'

@description('API image (ghcr.io/...-api:<sha>). Pushed before the first deploy; on a re-run pass the running image, or the deploy rolls it back.')
param apiImage string

@description('Azure OpenAI endpoint, e.g. https://<name>.openai.azure.com/.')
param azureOpenAiEndpoint string

@description('Azure OpenAI API version, as in .env.')
param azureOpenAiApiVersion string

@description('Azure OpenAI chat deployment the API answers with.')
param azureOpenAiAnswerDeployment string

@description('Deployment the agent runs on (SPEC §17.4); empty turns the agent path off.')
param azureOpenAiAgentDeployment string = azureOpenAiAnswerDeployment

@secure()
@description('Azure OpenAI key. Typed at the prompt, never committed.')
param azureOpenAiApiKey string

@secure()
@description('Postgres admin password. Typed at the prompt, never committed.')
param dbAdminPassword string

@description('Langfuse public key; empty turns tracing off.')
param langfusePublicKey string = ''

@secure()
@description('Langfuse secret key; empty turns tracing off.')
param langfuseSecretKey string = ''

@description('Langfuse region URL, e.g. https://cloud.langfuse.com.')
param langfuseHost string = ''

@description('Comma-separated SPA origins allowed by CORS (SPEC §8.2): the `webUrl` output, e.g. https://<name>.azurestaticapps.net.')
param corsOrigins string = ''

var tags = { project: 'luatgt', env: 'prod' }

resource rg 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: resourceGroupName
  location: location
  tags: tags
}

var alertAt = { actual10: 20, actual25: 50, actual50: 100 } // % of $50

// SPEC §8.4 guardrail 1: alerts at $10 / $25 / $50 of actual monthly cost.
resource budget 'Microsoft.Consumption/budgets@2023-11-01' = {
  name: 'luatgt-monthly'
  properties: {
    category: 'Cost'
    amount: 50
    timeGrain: 'Monthly'
    timePeriod: { startDate: budgetStartDate }
    notifications: toObject(items(alertAt), a => a.key, a => {
      enabled: true
      operator: 'GreaterThanOrEqualTo'
      threshold: a.value
      thresholdType: 'Actual'
      contactEmails: [alertEmail]
    })
  }
}

module app 'app.bicep' = {
  name: 'luatgt-app'
  scope: rg
  dependsOn: [budget] // alerts exist before anything billed (plan M6b)
  params: {
    location: location
    tags: tags
    githubRepo: githubRepo
    apiImage: apiImage
    azureOpenAiEndpoint: azureOpenAiEndpoint
    azureOpenAiApiVersion: azureOpenAiApiVersion
    azureOpenAiAnswerDeployment: azureOpenAiAnswerDeployment
    azureOpenAiAgentDeployment: azureOpenAiAgentDeployment
    azureOpenAiApiKey: azureOpenAiApiKey
    dbAdminPassword: dbAdminPassword
    langfusePublicKey: langfusePublicKey
    langfuseSecretKey: langfuseSecretKey
    langfuseHost: langfuseHost
    corsOrigins: corsOrigins
  }
}

module web 'web.bicep' = {
  name: 'luatgt-web'
  scope: rg
  params: {
    location: location
    tags: tags
    deployerName: app.outputs.deployerName // after the identity exists
  }
}

output resourceGroup string = rg.name
output webUrl string = web.outputs.webUrl
output apiUrl string = app.outputs.apiUrl
output containerAppName string = app.outputs.containerAppName
output postgresServer string = app.outputs.postgresServer
output postgresFqdn string = app.outputs.postgresFqdn
output deployClientId string = app.outputs.deployClientId

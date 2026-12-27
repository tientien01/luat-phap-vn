// Resource-group part of main.bicep: Postgres + pgvector, Container Apps,
// the GitHub OIDC identity and the log workspace (SPEC §8.3).
param location string
param tags object
param githubRepo string
param apiImage string
param azureOpenAiEndpoint string
param azureOpenAiApiVersion string
param azureOpenAiAnswerDeployment string
param azureOpenAiAgentDeployment string
@secure()
param azureOpenAiApiKey string
@secure()
param dbAdminPassword string
param langfusePublicKey string
@secure()
param langfuseSecretKey string
param langfuseHost string
param corsOrigins string

var suffix = uniqueString(resourceGroup().id)
var dbUser = 'luatgt'
var dbName = 'luatgt'
var tracing = !empty(langfusePublicKey) && !empty(langfuseSecretKey)

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'log-luatgt-${suffix}'
  location: location
  tags: tags
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
    workspaceCapping: { dailyQuotaGb: json('0.2') } // cost cap (SPEC §8.4)
  }
}

resource pg 'Microsoft.DBforPostgreSQL/flexibleServers@2024-08-01' = {
  name: 'psql-luatgt-${suffix}'
  location: location
  tags: tags
  sku: { name: 'Standard_B1ms', tier: 'Burstable' } // 12-month free services
  properties: {
    version: '16'
    administratorLogin: dbUser
    administratorLoginPassword: dbAdminPassword
    storage: { storageSizeGB: 32, autoGrow: 'Disabled' } // free tier: 32 GB
    backup: { backupRetentionDays: 7, geoRedundantBackup: 'Disabled' }
    highAvailability: { mode: 'Disabled' }
    network: { publicNetworkAccess: 'Enabled' }
  }
}

resource pgVector 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2024-08-01' = {
  parent: pg
  name: 'azure.extensions'
  properties: { value: 'VECTOR', source: 'user-override' }
}

resource pgDb 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2024-08-01' = {
  parent: pg
  name: dbName
  properties: { charset: 'UTF8', collation: 'en_US.utf8' }
  dependsOn: [pgVector] // server parameter writes and DB creation conflict when parallel
}

// shortcut: Consumption Container Apps have no fixed outbound IP, so the
// server admits Azure-hosted clients, any tenant's (still password + TLS),
// and the app logs in as the admin; the data is public law text, reloadable
// with luatgt.db.load. Move to a VNet and a least-privilege app role if the
// stack ever holds private data or leaves the free tiers.
resource pgAzure 'Microsoft.DBforPostgreSQL/flexibleServers/firewallRules@2024-08-01' = {
  parent: pg
  name: 'AllowAzureServices'
  properties: { startIpAddress: '0.0.0.0', endIpAddress: '0.0.0.0' }
  dependsOn: [pgDb]
}

resource env 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: 'cae-luatgt-${suffix}'
  location: location
  tags: tags
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logs.properties.customerId
        sharedKey: logs.listKeys().primarySharedKey
      }
    }
  }
}

var secrets = concat(
  [
    { name: 'azure-openai-api-key', value: azureOpenAiApiKey }
    {
      name: 'database-url'
      value: 'postgresql://${dbUser}:${uriComponent(dbAdminPassword)}@${pg.properties.fullyQualifiedDomainName}:5432/${dbName}?sslmode=require'
    }
  ],
  tracing ? [{ name: 'langfuse-secret-key', value: langfuseSecretKey }] : []
)

var envVars = concat(
  [
    { name: 'AZURE_OPENAI_ENDPOINT', value: azureOpenAiEndpoint }
    { name: 'AZURE_OPENAI_API_VERSION', value: azureOpenAiApiVersion }
    { name: 'AZURE_OPENAI_ANSWER_DEPLOYMENT', value: azureOpenAiAnswerDeployment }
    { name: 'AZURE_OPENAI_AGENT_DEPLOYMENT', value: azureOpenAiAgentDeployment } // empty: agent off
    { name: 'AZURE_OPENAI_API_KEY', secretRef: 'azure-openai-api-key' }
    { name: 'DATABASE_URL', secretRef: 'database-url' }
    { name: 'LUATGT_TRUSTED_PROXY', value: '1' } // client IP from Azure ingress
    { name: 'LUATGT_CORS_ORIGINS', value: corsOrigins }
  ],
  tracing
    ? [
        { name: 'LANGFUSE_PUBLIC_KEY', value: langfusePublicKey }
        { name: 'LANGFUSE_SECRET_KEY', secretRef: 'langfuse-secret-key' }
        { name: 'LANGFUSE_HOST', value: langfuseHost }
      ]
    : []
)

var health = { path: '/api/health', port: 8000 }

resource api 'Microsoft.App/containerApps@2024-03-01' = {
  name: 'ca-luatgt-api'
  location: location
  tags: tags
  properties: {
    managedEnvironmentId: env.id
    configuration: {
      activeRevisionsMode: 'Single'
      secrets: secrets
      ingress: {
        external: true
        targetPort: 8000
        transport: 'auto'
        allowInsecure: false
      }
    }
    template: {
      containers: [
        {
          name: 'api'
          image: apiImage
          resources: { cpu: json('2'), memory: '4Gi' }
          env: envVars
          probes: [
            // models load before the app answers: allow ~2.5 min (cold start, SPEC §8.3)
            { type: 'Startup', httpGet: health, initialDelaySeconds: 5, periodSeconds: 15, failureThreshold: 10, timeoutSeconds: 3 }
            { type: 'Readiness', httpGet: health, periodSeconds: 10, failureThreshold: 3, timeoutSeconds: 3 }
            { type: 'Liveness', httpGet: health, periodSeconds: 30, failureThreshold: 3, timeoutSeconds: 5 }
          ]
        }
      ]
      // SPEC §8.4: never leave minReplicas=1 on. One replica max: the rate
      // limiter is in memory (main.py RateLimiter).
      scale: { minReplicas: 0, maxReplicas: 1 }
    }
  }
}

// GitHub Actions deploys through OIDC with this identity (no stored secret).
resource deployer 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'id-luatgt-deploy'
  location: location
  tags: tags
}

resource githubOidc 'Microsoft.ManagedIdentity/userAssignedIdentities/federatedIdentityCredentials@2023-01-31' = {
  parent: deployer
  name: 'github-production'
  properties: {
    issuer: 'https://token.actions.githubusercontent.com'
    subject: 'repo:${githubRepo}:environment:production' // only jobs in the `production` environment
    audiences: ['api://AzureADTokenExchange']
  }
}

var contributor = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'b24988ac-6180-42a0-ab88-20f7382dd24c')
var reader = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'acdd72a7-3385-48ef-bd42-f606fba81ae7')

// Narrowest scope: the identity may change this container app only. Contributor
// also lists the app's secrets (OpenAI key, DB URL): the OIDC subject plus the
// `production` environment's main-only rule (README step 5) guard it.
resource deployerOnApi 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(api.id, deployer.id, contributor)
  scope: api
  properties: {
    roleDefinitionId: contributor
    principalId: deployer.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

// `az containerapp update` also reads the app's environment.
resource deployerReadsGroup 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(resourceGroup().id, deployer.id, reader)
  properties: {
    roleDefinitionId: reader
    principalId: deployer.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

output apiUrl string = 'https://${api.properties.configuration.ingress.fqdn}'
output containerAppName string = api.name
output postgresServer string = pg.name
output postgresFqdn string = pg.properties.fullyQualifiedDomainName
output deployClientId string = deployer.properties.clientId
output deployerName string = deployer.name

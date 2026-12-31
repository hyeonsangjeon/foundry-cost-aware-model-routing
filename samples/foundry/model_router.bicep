// Create the same deployments as create_deployments.sh and the role assignment from
// grant_access.sh, on a Foundry resource that already exists.
//
//   az login
//   az deployment group what-if --resource-group '<resource-group>' \
//     --template-file samples/foundry/model_router.bicep --parameters account='<resource>'
//
// `what-if` only shows what would change. To make the changes, use `create` instead.
// If you have already run grant_access.sh, this fails with RoleAssignmentExists, because it
// assigns the same role to the same identity again. Use one of the two.

@description('Name of the Foundry resource')
param account string

@description('Limit of each deployment in units of 1,000 tokens a minute')
param capacity int = 60

@description('Object ID of the identity that calls the models (default: whoever deploys this)')
param principalId string = deployer().objectId

@allowed(['User', 'Group', 'ServicePrincipal'])
param principalType string = 'User'

resource foundry 'Microsoft.CognitiveServices/accounts@2025-10-01-preview' existing = {
  name: account
}

// --8<-- [start:bicep]
var routers = [
  { name: 'model-router-cost', mode: 'cost' }
  { name: 'model-router', mode: 'balanced' }
  { name: 'model-router-quality', mode: 'quality' }
]

// Azure takes one deployment change at a time on a resource, so this can't run in parallel.
@batchSize(1)
resource router 'Microsoft.CognitiveServices/accounts/deployments@2025-10-01-preview' = [
  for item in routers: {
    parent: foundry
    name: item.name
    sku: { name: 'GlobalStandard', capacity: capacity }
    properties: {
      model: { format: 'OpenAI', name: 'model-router', version: '2025-11-18' }
      routing: { mode: item.mode }
    }
  }
]
// --8<-- [end:bicep]

var models = [
  { name: 'gpt-5.4-nano', version: '2026-03-17' }
  { name: 'gpt-5.4-mini', version: '2026-03-17' }
  { name: 'gpt-5.4', version: '2026-03-05' }
  { name: 'gpt-5.6-sol', version: '2026-07-09' }
]

@batchSize(1)
resource direct 'Microsoft.CognitiveServices/accounts/deployments@2025-10-01-preview' = [
  for item in models: {
    parent: foundry
    name: item.name
    sku: { name: 'GlobalStandard', capacity: capacity }
    properties: {
      model: { format: 'OpenAI', name: item.name, version: item.version }
    }
    dependsOn: [router]
  }
]

// The ID of the built-in role "Cognitive Services OpenAI User".
var openAIUser = '5e0bd9bd-7b93-4f28-af87-19fc36ad61bd'

resource access 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: foundry
  name: guid(foundry.id, principalId, openAIUser)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', openAIUser)
    principalId: principalId
    principalType: principalType
  }
}

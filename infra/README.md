# Azure deploy (SPEC §8.3–8.5)

`main.bicep` creates everything in one subscription deployment: resource group
`rg-luatgt-prod` (tags `project=luatgt`, `env=prod`), a monthly budget with
alerts at $10 / $25 / $50 (created before anything billed), Postgres Flexible
B1ms with `vector`, a Container Apps environment and the API app (2 vCPU /
4 GiB, 0–1 replicas), a log workspace capped at 0.2 GB/day, and the managed
identity GitHub Actions uses through OIDC (no stored Azure secret).

Commands are PowerShell from the repo root unless marked Git Bash. Replace
each `"<...>"` including its quotes' content. Secrets are typed at masked
prompts, so they never land in a file or in PowerShell history.

## One-time setup

1. Azure CLI and login:

   ```powershell
   winget install -e --id Microsoft.AzureCLI   # then open a new terminal
   az login
   az account show --query "{name:name, id:id}"
   az bicep build --file infra/main.bicep --stdout > $null   # lint + compile
   ```

2. Model release (plan M6b #3; once per model export). Git Bash, so the tar
   bytes match the hashes pinned in `models/int8-assets.sha256`; after a new
   export, regenerate that file from the uploaded tars:

   ```bash
   for m in bge-m3 bge-reranker-v2-m3; do tar -cf $m-int8.tar models/onnx/$m/int8; done
   sha256sum *-int8.tar                         # must match models/int8-assets.sha256
   gh release create models-int8-v1 *-int8.tar --title "ONNX int8 models" \
     --notes "bge-m3 and bge-reranker-v2-m3, int8 (models/export_onnx.py)"
   ```

3. First image, from this machine: `deploy-api.yml` runs on `main` only, and
   the app needs an image to start. Docker Desktop must be running:

   ```powershell
   gh auth refresh --scopes write:packages
   gh auth token | docker login ghcr.io -u tientien01 --password-stdin
   $img = "ghcr.io/tientien01/luat-phap-vn-api:$(git rev-parse HEAD)"
   docker build --label "org.opencontainers.image.source=https://github.com/tientien01/luat-phap-vn" -t $img .
   docker push $img
   ```

   Then on GitHub → your profile → Packages → `luat-phap-vn-api` → Package
   settings: (a) Change visibility → Public, so Container Apps pulls without a
   registry password; (b) Manage Actions access → add `luat-phap-vn` with the
   Write role, so `deploy-api.yml` can push later images.

4. Deploy the stack. `az` prompts (masked) for `azureOpenAiApiKey` and
   `dbAdminPassword` (20+ letters and digits: it goes into a URL). Endpoint,
   API version and deployment are the values in your `.env`. Without Langfuse,
   drop the `$lfs` line and the three `langfuse*` parameters:

   ```powershell
   $lfs = Read-Host "Langfuse secret key" -AsSecureString
   az deployment sub create --name luatgt --location southeastasia `
     --template-file infra/main.bicep `
     --parameters apiImage=$img alertEmail="<you@example.com>" `
       azureOpenAiEndpoint="<endpoint>" azureOpenAiApiVersion="<version>" `
       azureOpenAiAnswerDeployment="<deployment>" `
       langfusePublicKey="<pk-lf-...>" langfuseHost="<https://cloud.langfuse.com>" `
       langfuseSecretKey=$([Net.NetworkCredential]::new('', $lfs).Password) `
     --query properties.outputs
   ```

   Keep the outputs (`apiUrl`, `postgresServer`, `postgresFqdn`,
   `deployClientId`). A policy or capacity refusal (region, SKU) stops here:
   report it, do not switch region silently (plan M6b Decisions).

5. GitHub settings for `deploy-api.yml` (identifiers, not secrets). The
   `production` environment admits `main` only, so no other branch can use
   the Azure identity:

   ```powershell
   $repo = "repos/tientien01/luat-phap-vn"
   gh api -X PUT "$repo/environments/production" `
     -F "deployment_branch_policy[protected_branches]=false" `
     -F "deployment_branch_policy[custom_branch_policies]=true"
   gh api -X POST "$repo/environments/production/deployment-branch-policies" -f name=main
   gh variable set AZURE_CLIENT_ID --body "<deployClientId>"
   gh variable set AZURE_TENANT_ID --body (az account show --query tenantId -o tsv)
   gh variable set AZURE_SUBSCRIPTION_ID --body (az account show --query id -o tsv)
   gh variable set AZURE_RESOURCE_GROUP --body rg-luatgt-prod
   ```

6. Load the corpus from this machine (needs `data/processed/`), through a
   firewall rule that exists only for the load:

   ```powershell
   $server = "<postgresServer>"; $fqdn = "<postgresFqdn>"
   $ip = Invoke-RestMethod https://api.ipify.org
   az postgres flexible-server firewall-rule create -g rg-luatgt-prod `
     --server-name $server --name load-once --start-ip-address $ip --end-ip-address $ip
   $pw = Read-Host "DB password" -AsSecureString
   $env:DATABASE_URL = "postgresql://luatgt:$([Net.NetworkCredential]::new('', $pw).Password)@${fqdn}:5432/luatgt?sslmode=require"
   uv run python -m luatgt.db.load
   Remove-Item Env:DATABASE_URL
   az postgres flexible-server firewall-rule delete -g rg-luatgt-prod `
     --server-name $server --name load-once --yes
   ```

## Check and measure

```powershell
$api = "<apiUrl>"
Invoke-RestMethod "$api/api/health"
uv run python eval/bench_api.py $api warm --n 20
uv run python eval/bench_api.py $api cold --runs 5   # ~80 min: 15 min idle per run
```

`cold` stops if a replica was still up (health answered in under 5 s).

## Day to day

- Deploys: merge to `main`; `deploy-api.yml` builds, pushes and rolls out.
- Demo: `az containerapp update -n ca-luatgt-api -g rg-luatgt-prod --min-replicas 1`,
  then `--min-replicas 0` right after (SPEC §8.4: never leave it on).
- Re-running `main.bicep` needs the running image, or it rolls back:
  `apiImage=$(az containerapp show -n ca-luatgt-api -g rg-luatgt-prod --query "properties.template.containers[0].image" -o tsv)`.
- Tear down: `az group delete -n rg-luatgt-prod` and
  `az consumption budget delete --budget-name luatgt-monthly`; `main.bicep`
  recreates both.

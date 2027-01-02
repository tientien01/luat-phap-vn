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

2. Models image (plan M6b #3; once per model export). The API `Dockerfile`
   copies the int8 models from it, pinned by digest; after a new export,
   push a new tag and put the printed digest into the `Dockerfile`:

   ```powershell
   gh auth refresh --scopes write:packages
   gh auth token | docker login ghcr.io -u tientien01 --password-stdin
   $m = "ghcr.io/tientien01/luat-phap-vn-models:int8-v1"
   docker build -f models/Dockerfile --label "org.opencontainers.image.source=https://github.com/tientien01/luat-phap-vn" -t $m .
   docker push $m   # prints "digest: sha256:..."
   ```

   The fast path's small reranker (decision 0007) is an image of its own; export it
   first with `uv run --group embed --group ingest python models/export_rerankers.py lupe`:

   ```powershell
   $l = "ghcr.io/tientien01/luat-phap-vn-models:lupe-int8-v1"
   docker build -f models/lupe.Dockerfile --label "org.opencontainers.image.source=https://github.com/tientien01/luat-phap-vn" -t $l .
   docker push $l
   ```

   Same for the violation-record vectors (step 2b; after every change of
   `data/processed/violations.jsonl`, together with step 6). The file name is
   a hash of the records: run `uv run python scripts/mcp_demo.py` once to
   write the new file, put its name in `models/match.Dockerfile`, push a new
   tag and pin its digest in the `Dockerfile`. With old vectors the API still
   answers, but the agent warms up for minutes after every cold start:

   ```powershell
   $v = "ghcr.io/tientien01/luat-phap-vn-models:match-v1"
   docker build -f models/match.Dockerfile --label "org.opencontainers.image.source=https://github.com/tientien01/luat-phap-vn" -t $v data/processed/e
   docker push $v
   ```

3. First image, from this machine: `deploy-api.yml` runs on `main` only, and
   the app needs an image to start. Docker Desktop must be running:

   ```powershell
   $img = "ghcr.io/tientien01/luat-phap-vn-api:$(git rev-parse HEAD)"
   docker build --label "org.opencontainers.image.source=https://github.com/tientien01/luat-phap-vn" -t $img .
   docker push $img
   ```

   Then on GitHub → your profile → Packages, for both `luat-phap-vn-api` and
   `luat-phap-vn-models` → Package settings: (a) Change visibility → Public,
   so Container Apps and CI pull without a registry password; (b) Manage
   Actions access → add `luat-phap-vn` (Write for `-api`, so
   `deploy-api.yml` can push later images; Read for `-models`).

4. Deploy the stack. `az` prompts (masked) for `azureOpenAiApiKey` and
   `dbAdminPassword` (20+ letters and digits: it goes into a URL). Endpoint,
   API version and deployment are the values in your `.env`. Without Langfuse,
   drop the `$lfs` line and the three `langfuse*` parameters:

   ```powershell
   $lfs = Read-Host "Langfuse secret key" -AsSecureString
   az deployment sub create --name luatgt --location eastasia `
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
   # a timeout here: the network may leave through several addresses; add one
   # rule per address (compare ipify.org, ifconfig.me, icanhazip.com)
   $pw = Read-Host "DB password" -AsSecureString
   $env:DATABASE_URL = "postgresql://luatgt:$([Net.NetworkCredential]::new('', $pw).Password)@${fqdn}:5432/luatgt?sslmode=require"
   uv run python -m luatgt.db.load
   Remove-Item Env:DATABASE_URL
   az postgres flexible-server firewall-rule delete -g rg-luatgt-prod `
     --server-name $server --name load-once --yes
   ```

H. **SPA on Static Web Apps (Free).** `web.bicep` alone needs no secret:

   ```powershell
   az deployment group create -g rg-luatgt-prod -n luatgt-web -f infra/web.bicep `
     -p location=eastasia tags='{\"project\":\"luatgt\",\"env\":\"prod\"}' `
     --query properties.outputs.webUrl.value -o tsv          # → $web
   # CORS: the API admits the SPA origin only (SPEC §8.2)
   az containerapp update -n ca-luatgt-api -g rg-luatgt-prod `
     --set-env-vars LUATGT_CORS_ORIGINS=$web
   gh variable set API_URL --body "<apiUrl>"                   # deploy-web.yml builds with it
   ```

   First deploy from this machine (`deploy-web.yml` runs only on `main`):

   ```powershell
   cd web; $env:VITE_API_BASE = "<apiUrl>"; npm ci; npm run build
   $env:SWA_CLI_DEPLOYMENT_TOKEN = az staticwebapp secrets list -n swa-luatgt `
     -g rg-luatgt-prod --query properties.apiKey -o tsv
   npx --yes @azure/static-web-apps-cli@2.1.0 deploy dist --env production
   Remove-Item Env:SWA_CLI_DEPLOYMENT_TOKEN
   ```

   `web/public/staticwebapp.config.json` sets the CSP; its `connect-src`
   names the API URL, so update it if the API moves.

## Check and measure

```powershell
$api = "<apiUrl>"
Invoke-RestMethod "$api/api/health"
uv run python eval/bench_api.py $api warm --n 20
uv run python eval/bench_api.py $api cold --runs 5   # ~80 min: 15 min idle per run
```

`cold` stops if a replica was still up (health answered in under 5 s).

## Day to day

- Deploys: merge to `main`; `deploy-api.yml` builds, pushes and rolls out;
  `deploy-web.yml` builds `web/` and deploys it when `web/**` changes.
- Demo: `az containerapp update -n ca-luatgt-api -g rg-luatgt-prod --min-replicas 1`,
  then `--min-replicas 0` right after (SPEC §8.4: never leave it on).
- Re-running `main.bicep` needs the running image, or it rolls back:
  `apiImage=$(az containerapp show -n ca-luatgt-api -g rg-luatgt-prod --query "properties.template.containers[0].image" -o tsv)`,
  and `corsOrigins=<webUrl>` (output `webUrl`), or the API drops CORS and
  every SPA call fails.
- Tear down: `az group delete -n rg-luatgt-prod` and
  `az consumption budget delete --budget-name luatgt-monthly`; `main.bicep`
  recreates both.

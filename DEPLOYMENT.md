# Deploy the MCP server

This repository deploys its existing Python MCP HTTP server as a Railway container
through [Deployer](https://github.com/dapidicom/deployer). `.deploy.yml` declares
only `dev`, service `fdb-mcp`, one replica, and a persistent volume at `/data`.
`Dockerfile.railway` serves `0.0.0.0:8080`, with a public `/healthz` check and
bearer-authenticated `/mcp`. The original Dockerfile remains available for local
use on port 8765.

The Railway entry point initializes ownership and mode of the mounted directory,
then drops to UID/GID 10001 before starting the app. A new volume can therefore
be root-owned without running the MCP server as root. Files created by the app
are retained across deployments. An imported backup must also be readable and
writable by UID/GID 10001. Manage volume backups in Railway; rollback does not
restore file contents. This instance stores one person's profile.

## Operator prerequisites

Confirm all of these before the first workflow dispatch:

- Allow the repository owner (`leonj1` for the current origin) in the token
  exchange's `ALLOWED_GITHUB_ORGS`. Confirm support if the owner is a personal
  account rather than an organization.
- Give Deployer's server-side `GITHUB_TOKEN` access to this repository's contents
  and commits, including private repositories. The Actions token is separate.
- Enable Railway shared infrastructure in Deployer, with the operator's account
  or workspace token and project. No project ID or cloud credentials belong in
  this repository.
- Grant the Railway GitHub App access to this repository and ensure a Railway
  project member has contributor access to it.
- Confirm the existing Railway environment selected by the operator. Deployer
  defaults to Railway's `production` environment unless the operator sets
  `DEPLOYER_RAILWAY_ENVIRONMENT` to another existing environment. The `dev` name
  here labels the Deployer service and records; it does not create a Railway
  environment. No production Deployer environment is configured.
- Supply `FDB_MCP_TOKEN` directly in the Railway service's variables. Generate a
  random bearer token of at least 32 characters using the command in the README.
  Store its value outside git. SMTP credentials are optional and are not required
  for the manual email-sending MCP workflow.

These prerequisites have not been confirmed by this repository setup. The
workflow requires the operator to explicitly check `prerequisites_confirmed`.
If the first deployment reports `missing-secrets`, populate `FDB_MCP_TOKEN` on
the created Railway service and retry; do not remove the secret declaration.

## First dev deployment

1. Commit and push these files to the repository's actual default branch.
2. After confirming the prerequisites, open **Actions → Deploy dev through
   Deployer → Run workflow**, select the default branch, and check the
   prerequisites input. There are no push or pull-request deployment triggers
   in this workflow.
3. The job runs the tests, builds the real Railway image locally, and checks
   persistent writes, permissions, health, and bearer authentication. Railway
   rebuilds that default-branch commit itself, so CI uploads no artifact.
4. The job requests GitHub OIDC with audience **`https://internal.dapidi.com`**,
   exchanges it at `https://gh-token-exchange.dapidi.com/token`, and posts the
   complete parsed manifest, repository, full commit SHA, and empty artifact to
   `https://deployer.dapidi.com`. It waits up to 30 minutes for a terminal result.
   The current `dapidicom/deployer@v1` Action sends an incomplete manifest and is
   deliberately not used.
5. On success, use the Deploy record's generated `publicDomain` with HTTPS.
   Verify `/healthz`, then configure your MCP client for
   `https://<publicDomain>/mcp` and the bearer header described in the README.

Railway connects the service to the default branch. **After the first deployment,
subsequent pushes can deploy automatically in Railway**, independently of this
manual Actions workflow. Confirm that behavior with the operator. One volume and
one replica serialize access to the profile; deployments can briefly interrupt
service.

## Validation

Run `python -m unittest` and `actionlint .github/workflows/deploy.yml`. Validate
`.deploy.yml` against every declared environment with the current Deployer
source validator (`node src/cli/main.ts validate /path/to/checkout/.deploy.yml`
from a prepared Deployer checkout, using Node 24+). For Railway-only validation,
set `AWS_DEPLOYS_ENABLED=false`; no IAM policy allowlist is needed. Use the
current source rather than an older bundled CLI.

The manifest was checked using the current source parser and validator at
Deployer commit `e03dd150e5af526dd7aa3a6f0e23c1cc1065573f`.

To build locally when Docker is available:

```sh
docker build -f Dockerfile.railway -t fdb-mcp:deploy .
```

The workflow's container smoke check uses an isolated temporary volume and a
newly generated test token; it sends no email and deletes its test containers
and volume on exit.

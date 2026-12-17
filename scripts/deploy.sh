#!/usr/bin/env bash
# Build de l'image, chargement du catalogue dans BigQuery, déploiement Terraform.
# Usage : PROJECT_ID=mon-projet ./scripts/deploy.sh
set -euo pipefail
REGION=${REGION:-europe-west1}
IMAGE="$REGION-docker.pkg.dev/$PROJECT_ID/agent/agent-adk-gcp:latest"

terraform -chdir=infra init
terraform -chdir=infra apply -var="project_id=$PROJECT_ID" -var="image=$IMAGE" \
  -target=google_artifact_registry_repository.agent
gcloud builds submit --tag "$IMAGE" --project "$PROJECT_ID"
terraform -chdir=infra apply -var="project_id=$PROJECT_ID" -var="image=$IMAGE"
python - <<PY
import json
rows = json.load(open("src/agent_adk_gcp/data/catalog.json", encoding="utf-8"))
open("catalog.ndjson", "w", encoding="utf-8").write("\n".join(json.dumps(r, ensure_ascii=False) for r in rows))
PY
bq load --source_format=NEWLINE_DELIMITED_JSON --replace "$PROJECT_ID:produits.catalog" catalog.ndjson infra/catalog_schema.json
rm catalog.ndjson

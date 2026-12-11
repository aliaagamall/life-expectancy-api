#!/usr/bin/env bash
# One-time setup: creates the storage account that holds the Terraform remote state.
# Safe to re-run: it reuses the account if it already exists.
set -euo pipefail

LOCATION="${LOCATION:-germanywestcentral}"
TFSTATE_RG="${TFSTATE_RG:-rg-lifeexp-tfstate}"
CONTAINER="tfstate"

# ensure we are logged in
az account show > /dev/null 2>&1 || { echo "Run 'az login' first." >&2; exit 1; }

# reuse an existing state account if there is one
TFSTATE_SA=""
if az group show --name "$TFSTATE_RG" > /dev/null 2>&1; then
  TFSTATE_SA=$(az storage account list -g "$TFSTATE_RG" --query "[0].name" -o tsv)
fi

if [ -z "$TFSTATE_SA" ]; then
  TFSTATE_SA="stlifeexptf$(openssl rand -hex 3)"
  echo "Creating resource group and storage account: $TFSTATE_SA"
  az group create --name "$TFSTATE_RG" --location "$LOCATION" > /dev/null
  az storage account create \
    --name "$TFSTATE_SA" \
    --resource-group "$TFSTATE_RG" \
    --location "$LOCATION" \
    --sku Standard_LRS \
    --kind StorageV2 \
    --min-tls-version TLS1_2 \
    --allow-blob-public-access false > /dev/null
else
  echo "Reusing existing storage account: $TFSTATE_SA"
fi

# the signed-in user needs data-plane access to read/write blobs
SA_ID=$(az storage account show -n "$TFSTATE_SA" -g "$TFSTATE_RG" --query id -o tsv)
USER_ID=$(az ad signed-in-user show --query id -o tsv)
ROLE="Storage Blob Data Contributor"

if [ -z "$(az role assignment list --assignee "$USER_ID" --role "$ROLE" --scope "$SA_ID" --query "[0].id" -o tsv)" ]; then
  echo "Granting '$ROLE' to the signed-in user (waiting for propagation)..."
  az role assignment create --assignee "$USER_ID" --role "$ROLE" --scope "$SA_ID" > /dev/null
  sleep 60
fi

# retry because role assignments can take a while to propagate
for attempt in 1 2 3 4 5; do
  if az storage container create --name "$CONTAINER" --account-name "$TFSTATE_SA" --auth-mode login > /dev/null 2>&1; then
    break
  fi
  [ "$attempt" -eq 5 ] && { echo "Could not create container, check your permissions." >&2; exit 1; }
  echo "Waiting for role propagation (attempt $attempt/5)..."
  sleep 30
done

cat <<EOF

Terraform backend is ready. Use these values in infra/providers.tf:

  resource_group_name  = "$TFSTATE_RG"
  storage_account_name = "$TFSTATE_SA"
  container_name       = "$CONTAINER"
  key                  = "life-expectancy.tfstate"
EOF
#!/usr/bin/env bash

set -Eeuo pipefail

# ==========================================
# Azure Infrastructure Teardown
# ==========================================

# Resource Groups
APP_RG="rg-lifeexp"
STATE_RG="rg-lifeexp-tfstate"

# Resolve Terraform directory relative to this script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INFRA_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

echo
echo "=========================================="
echo "       Azure Infrastructure Teardown"
echo "=========================================="
echo

# ------------------------------------------
# 1. Check required tools
# ------------------------------------------

for cmd in az terraform; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "ERROR: $cmd is not installed."
        exit 1
    fi
done

# ------------------------------------------
# 2. Check Azure login
# ------------------------------------------

if ! az account show >/dev/null 2>&1; then
    echo "ERROR: You are not logged in to Azure."
    echo "Run: az login"
    exit 1
fi

echo "Current Azure subscription:"
az account show \
    --query '{Name:name, SubscriptionId:id}' \
    --output table

echo
echo "Resources scheduled for deletion:"
echo "  - Application Resource Group: $APP_RG"
echo "  - Terraform State Resource Group: $STATE_RG"
echo "  - Azure Container Registry and images"
echo "  - Container Apps and monitoring resources"
echo "  - Application storage resources"
echo "  - Remote Terraform state and its storage"
echo

# ------------------------------------------
# 3. Explicit confirmation
# ------------------------------------------

read -r -p "Type DELETE-ALL-AZURE to continue: " CONFIRM

if [[ "$CONFIRM" != "DELETE-ALL-AZURE" ]]; then
    echo
    echo "Cleanup cancelled. No resources were deleted."
    exit 0
fi

# ------------------------------------------
# 4. Initialize Terraform
# ------------------------------------------

echo
echo "[1/4] Initializing Terraform..."

terraform -chdir="$INFRA_DIR" init -reconfigure

# ------------------------------------------
# 5. Destroy application infrastructure
# ------------------------------------------

echo
echo "[2/4] Destroying Azure infrastructure..."

terraform -chdir="$INFRA_DIR" destroy -auto-approve

echo
echo "Terraform destroy completed successfully."

# ------------------------------------------
# 6. Delete application Resource Group
# ------------------------------------------

echo
echo "[3/4] Checking application Resource Group..."

if [[ "$(az group exists --name "$APP_RG")" == "true" ]]; then
    echo "Deleting Resource Group: $APP_RG"

    az group delete \
        --name "$APP_RG" \
        --yes

    echo "Application Resource Group deletion requested."
else
    echo "Application Resource Group does not exist. Skipping."
fi

# ------------------------------------------
# 7. Delete Terraform State Resource Group
# ------------------------------------------

echo
echo "Deleting Terraform State Resource Group..."

if [[ "$(az group exists --name "$STATE_RG")" == "true" ]]; then
    echo "Deleting Resource Group: $STATE_RG"

    az group delete \
        --name "$STATE_RG" \
        --yes

    echo "Terraform State Resource Group deletion requested."
else
    echo "Terraform State Resource Group does not exist. Skipping."
fi

# ------------------------------------------
# 8. Clean local Terraform files
# ------------------------------------------

echo
echo "[4/4] Cleaning local Terraform files..."

rm -rf "$INFRA_DIR/.terraform"

rm -f \
    "$INFRA_DIR/terraform.tfstate" \
    "$INFRA_DIR/terraform.tfstate.backup"

echo
echo "=========================================="
echo "       Azure Cleanup Completed"
echo "=========================================="
echo
echo "Deleted:"
echo "  - Application infrastructure"
echo "  - Container Registry and images"
echo "  - Application storage resources"
echo "  - Terraform remote state resources"
echo "  - Local Terraform working data"
echo
echo "Your source code and Docker Compose files"
echo "have not been deleted."
echo

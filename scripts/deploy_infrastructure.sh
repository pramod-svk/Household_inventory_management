#!/bin/bash
set -e

echo "=========================================="
echo "Deploying AWS Infrastructure with Terraform"
echo "=========================================="

cd terraform

echo "Initializing Terraform..."
terraform init

echo "Validating Terraform configuration..."
terraform validate

echo "Planning deployment..."
terraform plan -out=tfplan

read -p "Do you want to apply this plan? (yes/no): " confirm
if [ "$confirm" != "yes" ]; then
    echo "Deployment cancelled."
    exit 0
fi

echo "Applying Terraform configuration..."
terraform apply tfplan

echo "Saving outputs..."
terraform output > ../terraform_outputs.txt

echo "=========================================="
echo "Infrastructure deployed successfully!"
echo "=========================================="
echo ""
echo "Important outputs:"
terraform output api_gateway_url
terraform output cognito_user_pool_id
terraform output cognito_client_id
terraform output cloudfront_domain
echo ""
echo "Next steps:"
echo "1. Run ./scripts/update_frontend_config.sh to update frontend configuration"
echo "2. Run ./scripts/deploy_frontend.sh to deploy the frontend"
echo "=========================================="

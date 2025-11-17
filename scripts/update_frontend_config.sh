#!/bin/bash
set -e

echo "=========================================="
echo "Updating Frontend Configuration"
echo "=========================================="

cd terraform

echo "Retrieving Terraform outputs..."
AWS_REGION=$(terraform output -raw aws_region 2>/dev/null || echo "us-east-1")
COGNITO_USER_POOL_ID=$(terraform output -raw cognito_user_pool_id)
COGNITO_CLIENT_ID=$(terraform output -raw cognito_client_id)
API_URL=$(terraform output -raw api_gateway_url)

cd ../frontend

echo "Creating frontend .env file..."
cat > .env << EOF
VITE_AWS_REGION=${AWS_REGION}
VITE_COGNITO_USER_POOL_ID=${COGNITO_USER_POOL_ID}
VITE_COGNITO_CLIENT_ID=${COGNITO_CLIENT_ID}
VITE_API_URL=${API_URL}
EOF

echo "=========================================="
echo "Frontend configuration updated!"
echo "=========================================="
echo ""
echo "Configuration:"
echo "  AWS Region: ${AWS_REGION}"
echo "  Cognito User Pool ID: ${COGNITO_USER_POOL_ID}"
echo "  Cognito Client ID: ${COGNITO_CLIENT_ID}"
echo "  API URL: ${API_URL}"
echo ""
echo "Next step: Run ./scripts/deploy_frontend.sh"
echo "=========================================="

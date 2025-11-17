#!/bin/bash
set -e

echo "=========================================="
echo "Creating Test User in Cognito"
echo "=========================================="

cd terraform
USER_POOL_ID=$(terraform output -raw cognito_user_pool_id)
CLIENT_ID=$(terraform output -raw cognito_client_id)
cd ..

read -p "Enter email address: " EMAIL
read -sp "Enter password (min 8 chars, uppercase, lowercase, number): " PASSWORD
echo ""

echo "Creating user..."
aws cognito-idp sign-up \
  --client-id ${CLIENT_ID} \
  --username ${EMAIL} \
  --password ${PASSWORD} \
  --user-attributes Name=email,Value=${EMAIL}

echo "Confirming user..."
aws cognito-idp admin-confirm-sign-up \
  --user-pool-id ${USER_POOL_ID} \
  --username ${EMAIL}

echo "=========================================="
echo "User created and confirmed successfully!"
echo "=========================================="
echo ""
echo "Email: ${EMAIL}"
echo ""
echo "You can now login to the application with these credentials."
echo "=========================================="

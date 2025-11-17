#!/bin/bash
set -e

echo "=========================================="
echo "Deploying Frontend to S3 + CloudFront"
echo "=========================================="

cd frontend

echo "Building frontend..."
npm run build

cd ../terraform
FRONTEND_BUCKET=$(terraform output -raw frontend_bucket_name)
CLOUDFRONT_ID=$(terraform output -raw cloudfront_id)
cd ../frontend

echo "Uploading to S3 bucket: ${FRONTEND_BUCKET}..."
aws s3 sync dist/ s3://${FRONTEND_BUCKET}/ --delete

echo "Invalidating CloudFront cache..."
aws cloudfront create-invalidation \
  --distribution-id ${CLOUDFRONT_ID} \
  --paths "/*" \
  --query 'Invalidation.Id' \
  --output text

echo "=========================================="
echo "Frontend deployed successfully!"
echo "=========================================="
echo ""
echo "Your application is now available at:"
cd ../terraform
terraform output cloudfront_domain
echo ""
echo "Note: CloudFront cache invalidation may take a few minutes."
echo "=========================================="

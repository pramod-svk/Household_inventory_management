#!/bin/bash
set -e

echo "=========================================="
echo "Packaging Lambda function..."
echo "=========================================="

cd backend

echo "Creating build directory..."
rm -rf build
mkdir -p build

echo "Installing dependencies..."
poetry export -f requirements.txt --output build/requirements.txt --without-hashes
pip install -r build/requirements.txt -t build/ --quiet

echo "Copying application code..."
cp -r app build/

echo "Creating zip package..."
cd build
zip -r ../lambda_package.zip . -x "*.pyc" -x "*__pycache__*" -q
cd ..

echo "Moving package to Terraform module..."
mkdir -p ../terraform/modules/lambda
mv lambda_package.zip ../terraform/modules/lambda/

echo "=========================================="
echo "Lambda package created successfully!"
echo "Location: terraform/modules/lambda/lambda_package.zip"
echo "=========================================="

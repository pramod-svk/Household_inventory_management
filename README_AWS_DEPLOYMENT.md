# AWS Deployment - Household Inventory App

Complete guide and automation scripts for deploying the household inventory application to AWS using Terraform.

## Quick Start

```bash
# 1. Package Lambda function
./scripts/package_lambda.sh

# 2. Deploy infrastructure
./scripts/deploy_infrastructure.sh

# 3. Update frontend configuration
./scripts/update_frontend_config.sh

# 4. Deploy frontend
./scripts/deploy_frontend.sh

# 5. Create a test user
./scripts/create_test_user.sh
```

## Architecture

**AWS Services:**
- **Amazon Cognito**: User authentication
- **API Gateway**: RESTful API endpoint with JWT authorization
- **AWS Lambda**: Serverless FastAPI backend
- **DynamoDB**: NoSQL database for inventory items
- **S3**: Image storage + frontend hosting
- **CloudFront**: CDN for frontend distribution

## Prerequisites

1. **AWS Account**: Configured with AWS CLI
   ```bash
   aws configure
   ```

2. **Required Tools**:
   - Terraform >= 1.0
   - Python 3.12 + Poetry
   - Node.js >= 18
   - Docker (optional, for Lambda packaging)

3. **Verify Setup**:
   ```bash
   aws --version
   terraform --version
   python3 --version
   node --version
   ```

## Deployment Scripts

### 1. Package Lambda Function
```bash
./scripts/package_lambda.sh
```
- Exports Python dependencies
- Packages backend code
- Creates zip file for Lambda deployment
- Output: `terraform/modules/lambda/lambda_package.zip`

### 2. Deploy Infrastructure
```bash
./scripts/deploy_infrastructure.sh
```
- Initializes Terraform
- Creates all AWS resources:
  - DynamoDB tables
  - S3 buckets
  - Cognito User Pool
  - Lambda function
  - API Gateway
  - CloudFront distribution
- Saves outputs to `terraform_outputs.txt`

### 3. Update Frontend Configuration
```bash
./scripts/update_frontend_config.sh
```
- Retrieves Terraform outputs
- Creates `frontend/.env` with:
  - AWS region
  - Cognito User Pool ID
  - Cognito Client ID
  - API Gateway URL

### 4. Deploy Frontend
```bash
./scripts/deploy_frontend.sh
```
- Builds React frontend (`npm run build`)
- Uploads to S3 bucket
- Invalidates CloudFront cache
- Application becomes accessible via CloudFront URL

### 5. Create Test User
```bash
./scripts/create_test_user.sh
```
- Creates and confirms a user in Cognito
- Prompts for email and password
- User can immediately login to the application

## Manual Deployment Steps

If you prefer to deploy manually, see the complete guide in `AWS_DEPLOYMENT_COMPLETE_GUIDE.md`.

## Project Structure

```
household-inventory-app/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app with Mangum handler
│   │   ├── dynamodb_database.py # DynamoDB data layer
│   │   ├── s3_utils.py          # S3 presigned URL utilities
│   │   └── models.py            # Data models
│   └── pyproject.toml           # Python dependencies
├── frontend/
│   ├── src/                     # React application
│   ├── .env                     # AWS configuration (generated)
│   └── package.json             # Node dependencies
├── terraform/
│   ├── main.tf                  # Main Terraform configuration
│   ├── variables.tf             # Input variables
│   ├── outputs.tf               # Output values
│   └── modules/
│       ├── dynamodb/            # DynamoDB tables
│       ├── s3/                  # S3 buckets
│       ├── cognito/             # Cognito User Pool
│       ├── lambda/              # Lambda function
│       ├── api_gateway/         # API Gateway
│       └── cloudfront/          # CloudFront distribution
└── scripts/
    ├── package_lambda.sh        # Package Lambda function
    ├── deploy_infrastructure.sh # Deploy with Terraform
    ├── update_frontend_config.sh # Update frontend .env
    ├── deploy_frontend.sh       # Deploy frontend to S3
    └── create_test_user.sh      # Create Cognito user
```

## Key Changes from Current Deployment

### Backend Changes
1. **Database**: In-memory → DynamoDB
   - Persistent storage
   - No data loss on restart
   - Supports multiple instances

2. **Image Storage**: Base64 in DB → S3 with presigned URLs
   - Efficient storage
   - Direct browser uploads
   - No API Gateway payload limits

3. **Authentication**: Custom JWT → Cognito
   - Managed authentication service
   - No password handling in code
   - JWT validation by API Gateway

4. **Deployment**: Fly.io → AWS Lambda
   - True serverless
   - Auto-scaling
   - Pay per request

### Frontend Changes
1. **Authentication**: Custom API → AWS Amplify + Cognito
2. **Image Upload**: Base64 POST → Presigned URL PUT to S3
3. **Configuration**: Environment variables for AWS resources

## Testing

After deployment:

1. **Access Application**:
   ```bash
   cd terraform
   terraform output cloudfront_domain
   ```
   Open the CloudFront URL in your browser

2. **Test Authentication**:
   - Register a new user or use test user
   - Login with credentials
   - Verify JWT token in browser DevTools

3. **Test Inventory Operations**:
   - Add item with image
   - View items list
   - Filter by category
   - Delete item

4. **Check Logs**:
   ```bash
   # Lambda logs
   aws logs tail /aws/lambda/household-inventory-prod-api --follow
   
   # API Gateway logs
   aws logs tail /aws/apigateway/household-inventory-prod --follow
   ```

## Troubleshooting

### Lambda Package Issues
- **Error**: Package too large
- **Solution**: Use Lambda layers or container images

### CORS Errors
- **Error**: CORS policy blocking requests
- **Solution**: Update CORS in API Gateway and S3 bucket

### Authentication Failures
- **Error**: 401 Unauthorized
- **Solution**: 
  - Verify Cognito configuration
  - Check JWT authorizer settings
  - Ensure token is valid

### DynamoDB Access Denied
- **Error**: AccessDeniedException
- **Solution**: 
  - Verify Lambda IAM role permissions
  - Check table names in environment variables

### S3 Upload Failures
- **Error**: Failed to upload image
- **Solution**:
  - Verify presigned URL generation
  - Check S3 bucket CORS
  - Ensure Lambda has S3 permissions

## Cost Estimation

**Monthly costs for low usage (~100 users, 1000 requests/month):**
- DynamoDB: $1-2 (on-demand pricing)
- Lambda: $0-1 (free tier covers most usage)
- API Gateway: $1-2
- S3: $1-2 (storage + requests)
- CloudFront: $1-2
- Cognito: Free (up to 50,000 MAUs)

**Total: ~$5-10/month** for low usage

## Cleanup

To destroy all AWS resources:

```bash
cd terraform
terraform destroy
```

**Warning**: This will delete all data including:
- DynamoDB tables (all inventory items)
- S3 buckets (all images and frontend)
- Cognito users

## Next Steps

1. **Custom Domain**:
   - Register domain in Route 53
   - Create SSL certificate in ACM
   - Update CloudFront and Cognito

2. **Enhanced Security**:
   - Restrict CORS to specific domains
   - Add WAF rules
   - Enable CloudTrail
   - Rotate secrets

3. **Monitoring**:
   - CloudWatch dashboards
   - Alarms for errors/latency
   - X-Ray tracing

4. **CI/CD**:
   - GitHub Actions
   - Automated testing
   - Blue-green deployments

## Support

For detailed implementation guide, see `AWS_DEPLOYMENT_COMPLETE_GUIDE.md`.

For issues or questions, check the troubleshooting section or AWS documentation.

## Summary

This deployment provides:
- ✅ Production-ready AWS architecture
- ✅ Persistent data storage (DynamoDB)
- ✅ Scalable image storage (S3)
- ✅ Managed authentication (Cognito)
- ✅ Serverless compute (Lambda)
- ✅ Global CDN (CloudFront)
- ✅ Infrastructure as Code (Terraform)
- ✅ Automated deployment scripts

The application is fully serverless, scalable, and follows AWS best practices!

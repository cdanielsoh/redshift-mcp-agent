#!/bin/bash

# Deployment script for Redshift CDK stack

set -e

echo "🚀 Starting Redshift CDK deployment..."

# Activate virtual environment
source .venv/bin/activate

# Install/update dependencies
echo "📦 Installing dependencies..."
pip install -r requirements.txt

# Bootstrap CDK (only needed once per account/region)
echo "🔧 Bootstrapping CDK..."
cdk bootstrap

# Synthesize the CloudFormation template
echo "🏗️ Synthesizing CloudFormation template..."
cdk synth

# Deploy the stack
echo "🚀 Deploying Redshift stack..."
cdk deploy --require-approval never

echo "✅ Deployment completed!"
echo ""
echo "📋 Next steps:"
echo "1. Check the CloudFormation outputs for connection details"
echo "2. Retrieve master password from AWS Secrets Manager"
echo "3. Connect to Redshift using your preferred SQL client"
echo "4. Run the sample data script from Parameter Store"
echo ""
echo "💡 To get connection details:"
echo "   aws cloudformation describe-stacks --stack-name CdkRedshiftStack --query 'Stacks[0].Outputs'"
echo ""
echo "💡 To get master password:"
echo "   aws secretsmanager get-secret-value --secret-id <secret-arn> --query 'SecretString' --output text"
echo ""
echo "💡 To destroy the stack when done:"
echo "   cdk destroy"

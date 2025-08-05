# Redshift CDK Sample

This project creates a sample Amazon Redshift cluster using AWS CDK with Python 3.12. It includes VPC setup, security groups, sample data, and helper scripts for easy management.

## 🏗️ Architecture

The CDK stack creates:

- **VPC** with public and private subnets across 2 AZs
- **Redshift Cluster** (single-node dc2.large for cost optimization)
- **Security Groups** with appropriate ingress rules
- **Secrets Manager** secret for master user credentials
- **IAM Role** for Redshift with S3 and Glue permissions
- **Sample Data** script stored in Parameter Store
- **CloudFormation Outputs** for easy access to connection details

## 📋 Prerequisites

- AWS CLI configured with appropriate permissions
- Node.js (for CDK CLI)
- Python 3.12
- AWS CDK CLI installed (`npm install -g aws-cdk`)

## 🚀 Quick Start

### 1. Deploy the Stack

```bash
# Make the deploy script executable and run it
./deploy.sh
```

Or manually:

```bash
# Activate virtual environment
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Bootstrap CDK (only needed once per account/region)
cdk bootstrap

# Deploy the stack
cdk deploy
```

### 2. Get Connection Information

```bash
# Get formatted connection details
python redshift_helper.py

# Get connection info in JSON format
python redshift_helper.py --json

# Check cluster status
python redshift_helper.py --status
```

### 3. Connect to Redshift

Use the connection details from the helper script:

```bash
# Using psql (if installed)
psql -h <endpoint> -p 5439 -d sampledb -U admin

# Or use any SQL client with the JDBC URL:
# jdbc:redshift://<endpoint>:5439/sampledb
```

### 4. Load Sample Data

```bash
# Get the sample data script
python redshift_helper.py --sample-data > sample_data.sql

# Execute it in your SQL client or via psql
psql -h <endpoint> -p 5439 -d sampledb -U admin -f sample_data.sql
```

## 📊 Sample Data

The stack includes sample tables with data:

- **`sample_data.sales`** - Sales transactions
- **`sample_data.customers`** - Customer information  
- **`sample_data.products`** - Product catalog

Example queries to try:

```sql
-- Total sales by region
SELECT region, SUM(total_amount) as total_sales
FROM sample_data.sales 
GROUP BY region 
ORDER BY total_sales DESC;

-- Top selling products
SELECT product_name, SUM(quantity) as total_sold
FROM sample_data.sales 
GROUP BY product_name 
ORDER BY total_sold DESC;

-- Customer analysis
SELECT c.customer_name, c.country, SUM(s.total_amount) as total_spent
FROM sample_data.customers c
JOIN sample_data.sales s ON c.customer_id = s.customer_id
GROUP BY c.customer_name, c.country
ORDER BY total_spent DESC;
```

## 🔧 Configuration

### Environment-Specific Deployments

The stack supports different environments (dev, staging, prod):

```bash
# Deploy to staging
ENVIRONMENT=staging cdk deploy

# Deploy to production  
ENVIRONMENT=prod cdk deploy
```

### Configuration Options

Edit `config.py` to customize:

- Node types and cluster size
- Backup retention periods
- VPC configuration
- Security settings

## 📁 Project Structure

```
cdk-redshift/
├── app.py                 # CDK app entry point
├── cdk_redshift/
│   └── cdk_redshift_stack.py  # Main stack definition
├── config.py              # Environment configurations
├── redshift_helper.py     # Helper script for management
├── deploy.sh              # Deployment script
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

## 💰 Cost Optimization

The default configuration uses:

- **Single-node cluster** with `dc2.large` (smallest available)
- **1-day backup retention** (minimum)
- **Single NAT Gateway** for VPC
- **Minimal parameter groups**

**Estimated monthly cost**: ~$180-200 USD (varies by region)

## 🔒 Security Features

- **Encrypted at rest** using AWS managed keys
- **VPC isolation** with private subnets
- **Security groups** with minimal required access
- **Secrets Manager** for credential management
- **IAM roles** with least privilege access

## 🛠️ Management Commands

```bash
# Get connection information
python redshift_helper.py

# Check cluster status
python redshift_helper.py --status

# Get sample data script
python redshift_helper.py --sample-data

# View CloudFormation outputs
aws cloudformation describe-stacks --stack-name CdkRedshiftStack --query 'Stacks[0].Outputs'

# Get master password from Secrets Manager
aws secretsmanager get-secret-value --secret-id <secret-arn> --query 'SecretString' --output text
```

## 🧹 Cleanup

To avoid ongoing charges, destroy the stack when done:

```bash
cdk destroy
```

**⚠️ Warning**: This will permanently delete the Redshift cluster and all data!

## 🔍 Troubleshooting

### Common Issues

1. **Cluster not accessible**
   - Check security group rules
   - Verify VPC configuration
   - Ensure cluster is in "available" status

2. **Connection timeout**
   - Verify publicly_accessible is set to true
   - Check your IP is allowed in security group
   - Confirm cluster is in public subnet

3. **Authentication failed**
   - Retrieve correct password from Secrets Manager
   - Verify username is "admin"
   - Check cluster identifier

### Useful AWS CLI Commands

```bash
# List Redshift clusters
aws redshift describe-clusters

# Get cluster status
aws redshift describe-clusters --cluster-identifier <cluster-id>

# List secrets
aws secretsmanager list-secrets

# Get parameter from Parameter Store
aws ssm get-parameter --name "/redshift/sample-data-script"
```

## 📚 Additional Resources

- [Amazon Redshift Documentation](https://docs.aws.amazon.com/redshift/)
- [AWS CDK Python Reference](https://docs.aws.amazon.com/cdk/api/v2/python/)
- [Redshift SQL Reference](https://docs.aws.amazon.com/redshift/latest/dg/c_SQL_commands.html)
- [Redshift Best Practices](https://docs.aws.amazon.com/redshift/latest/dg/best-practices.html)

## 🤝 Contributing

Feel free to submit issues and enhancement requests!

## 📄 License

This project is licensed under the MIT License.

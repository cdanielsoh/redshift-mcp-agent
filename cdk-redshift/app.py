#!/usr/bin/env python3
import os
import aws_cdk as cdk
from cdk_redshift.simple_redshift_stack import SimpleRedshiftStack

app = cdk.App()

# Get environment variables for account and region
account = os.environ.get('CDK_DEFAULT_ACCOUNT', os.environ.get('AWS_ACCOUNT_ID'))
region = os.environ.get('CDK_DEFAULT_REGION', os.environ.get('AWS_DEFAULT_REGION', 'us-west-2'))

# Create the Redshift stack
SimpleRedshiftStack(
    app, 
    "SimpleRedshiftStack",
    env=cdk.Environment(account=account, region=region),
    description="Simple Redshift cluster with ra3.large node type"
)

app.synth()

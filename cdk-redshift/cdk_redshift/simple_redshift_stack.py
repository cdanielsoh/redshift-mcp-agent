from aws_cdk import (
    Stack,
    aws_ec2 as ec2,
    aws_redshift as redshift,
    aws_secretsmanager as secretsmanager,
    aws_iam as iam,
    aws_lambda as lambda_,
    aws_logs as logs,
    custom_resources as cr,
    CustomResource,
    CfnOutput,
    RemovalPolicy,
    Duration,
)
from constructs import Construct
import json

class SimpleRedshiftStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create VPC for Redshift cluster
        vpc = ec2.Vpc(
            self, "RedshiftVPC",
            max_azs=2,  # Use 2 availability zones
            nat_gateways=1,  # Single NAT gateway for cost optimization
            subnet_configuration=[
                ec2.SubnetConfiguration(
                    name="Public",
                    subnet_type=ec2.SubnetType.PUBLIC,
                    cidr_mask=24
                ),
                ec2.SubnetConfiguration(
                    name="Private",
                    subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS,
                    cidr_mask=24
                )
            ]
        )

        # Create security group for Redshift
        redshift_security_group = ec2.SecurityGroup(
            self, "RedshiftSecurityGroup",
            vpc=vpc,
            description="Security group for Redshift cluster",
            allow_all_outbound=True
        )

        # Allow inbound connections on Redshift port (5439) from anywhere (for development)
        redshift_security_group.add_ingress_rule(
            peer=ec2.Peer.any_ipv4(),
            connection=ec2.Port.tcp(5439),
            description="Allow Redshift access"
        )

        # Create subnet group for Redshift
        subnet_group = redshift.CfnClusterSubnetGroup(
            self, "RedshiftSubnetGroup",
            description="Subnet group for Redshift cluster",
            subnet_ids=[subnet.subnet_id for subnet in vpc.private_subnets]
        )

        # Create master user credentials in Secrets Manager
        master_user_secret = secretsmanager.Secret(
            self, "RedshiftMasterUserSecret",
            description="Master user credentials for Redshift cluster",
            generate_secret_string=secretsmanager.SecretStringGenerator(
                secret_string_template=json.dumps({"username": "admin"}),
                generate_string_key="password",
                exclude_characters=" \"'\\/@",
                password_length=32
            )
        )

        # Create IAM role for Redshift
        redshift_role = iam.Role(
            self, "RedshiftRole",
            assumed_by=iam.ServicePrincipal("redshift.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name("AmazonS3ReadOnlyAccess"),
                iam.ManagedPolicy.from_aws_managed_policy_name("AWSGlueConsoleFullAccess")
            ]
        )

        # Create IAM role for Redshift Data API access
        # This role will be used by applications/users to access Redshift via Data API
        redshift_data_api_role = iam.Role(
            self, "RedshiftDataAPIRole",
            assumed_by=iam.CompositePrincipal(
                iam.AccountRootPrincipal(),  # Allow account root to assume this role
                iam.ArnPrincipal(f"arn:aws:iam::{self.account}:root")  # Explicit account root
            ),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name("AmazonRedshiftDataFullAccess")
            ],
            inline_policies={
                "RedshiftDataAPIPolicy": iam.PolicyDocument(
                    statements=[
                        iam.PolicyStatement(
                            effect=iam.Effect.ALLOW,
                            actions=[
                                "redshift-data:*",
                                "redshift:GetClusterCredentials",
                                "redshift:DescribeClusters"
                            ],
                            resources=["*"]
                        )
                    ]
                )
            }
        )

        # Create Redshift cluster
        redshift_cluster = redshift.CfnCluster(
            self, "RedshiftCluster",
            cluster_type="single-node",  # Use single-node for development
            node_type="ra3.large",       # Use ra3.large (newer generation)
            db_name="sampledb",
            master_username=master_user_secret.secret_value_from_json("username").unsafe_unwrap(),
            master_user_password=master_user_secret.secret_value_from_json("password").unsafe_unwrap(),
            cluster_subnet_group_name=subnet_group.ref,
            vpc_security_group_ids=[redshift_security_group.security_group_id],
            iam_roles=[redshift_role.role_arn],
            publicly_accessible=True,  # Set to True for development access
            port=5439,
            encrypted=True,
            automated_snapshot_retention_period=1,  # Minimum backup retention for cost optimization
            preferred_maintenance_window="sun:03:00-sun:04:00"
        )

        # Create Lambda function to grant database permissions
        permissions_lambda_role = iam.Role(
            self, "PermissionsLambdaRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name("service-role/AWSLambdaBasicExecutionRole"),
                iam.ManagedPolicy.from_aws_managed_policy_name("AmazonRedshiftDataFullAccess")
            ],
            inline_policies={
                "SecretsManagerAccess": iam.PolicyDocument(
                    statements=[
                        iam.PolicyStatement(
                            effect=iam.Effect.ALLOW,
                            actions=[
                                "secretsmanager:GetSecretValue"
                            ],
                            resources=[master_user_secret.secret_arn]
                        )
                    ]
                )
            }
        )

        permissions_lambda = lambda_.Function(
            self, "RedshiftPermissionsLambda",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="redshift_permissions_handler.handler",
            role=permissions_lambda_role,
            timeout=Duration.minutes(5),
            code=lambda_.Code.from_asset("lambda"),
            log_retention=logs.RetentionDays.ONE_WEEK
        )

        # Create custom resource to grant permissions
        permissions_provider = cr.Provider(
            self, "RedshiftPermissionsProvider",
            on_event_handler=permissions_lambda,
            log_retention=logs.RetentionDays.ONE_WEEK
        )

        permissions_custom_resource = CustomResource(
            self, "RedshiftPermissionsCustomResource",
            service_token=permissions_provider.service_token,
            properties={
                "ClusterIdentifier": redshift_cluster.ref,
                "DatabaseName": "sampledb",
                "SecretArn": master_user_secret.secret_arn,
                "IamRoleName": "IAMR:AdminForDev"
            }
        )

        # Ensure the custom resource runs after the cluster is created
        permissions_custom_resource.node.add_dependency(redshift_cluster)

        # Outputs
        CfnOutput(
            self, "RedshiftDataAPIRoleArn",
            value=redshift_data_api_role.role_arn,
            description="ARN of the IAM role for Redshift Data API access"
        )

        CfnOutput(
            self, "RedshiftClusterEndpoint",
            value=redshift_cluster.attr_endpoint_address,
            description="Redshift cluster endpoint"
        )

        CfnOutput(
            self, "RedshiftClusterPort",
            value=str(redshift_cluster.attr_endpoint_port),
            description="Redshift cluster port"
        )

        CfnOutput(
            self, "RedshiftDatabaseName",
            value="sampledb",
            description="Redshift database name"
        )

        CfnOutput(
            self, "RedshiftMasterUserSecretArn",
            value=master_user_secret.secret_arn,
            description="ARN of the secret containing master user credentials"
        )

        CfnOutput(
            self, "RedshiftClusterIdentifier",
            value=redshift_cluster.ref,
            description="Redshift cluster identifier"
        )

        CfnOutput(
            self, "DatabasePermissionsStatus",
            value=permissions_custom_resource.get_att("Message").to_string(),
            description="Status of sample data creation and database permissions setup"
        )

        # Store important values as instance variables for potential use by other stacks
        self.redshift_cluster = redshift_cluster
        self.vpc = vpc
        self.master_user_secret = master_user_secret
        self.redshift_security_group = redshift_security_group
        self.redshift_data_api_role = redshift_data_api_role

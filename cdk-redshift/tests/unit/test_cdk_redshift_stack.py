import aws_cdk as core
import aws_cdk.assertions as assertions

from cdk_redshift.cdk_redshift_stack import CdkRedshiftStack

# example tests. To run these tests, uncomment this file along with the example
# resource in cdk_redshift/cdk_redshift_stack.py
def test_sqs_queue_created():
    app = core.App()
    stack = CdkRedshiftStack(app, "cdk-redshift")
    template = assertions.Template.from_stack(stack)

#     template.has_resource_properties("AWS::SQS::Queue", {
#         "VisibilityTimeout": 300
#     })

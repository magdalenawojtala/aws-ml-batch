import json

import pytest
from aws_cdk import App
from aws_cdk.assertions import Template

from infra.stack import BatchMLStack

IMAGE = "123456789012.dkr.ecr.eu-central-1.amazonaws.com/batch-ml@sha256:" + "a" * 64


@pytest.fixture(scope="module")
def template(tmp_path_factory):
    app = App(outdir=str(tmp_path_factory.mktemp("cdk")))
    stack = BatchMLStack(app, "TestLab", image_uri=IMAGE)
    result = Template.from_stack(stack)
    app.synth()
    return result


def test_storage_and_compute(template):
    template.has_resource_properties("AWS::S3::Bucket", {"VersioningConfiguration": {"Status": "Enabled"},
        "PublicAccessBlockConfiguration": {"BlockPublicAcls": True, "BlockPublicPolicy": True, "IgnorePublicAcls": True, "RestrictPublicBuckets": True}})
    template.resource_count_is("AWS::Batch::JobDefinition", 2)
    template.resource_count_is("AWS::StepFunctions::StateMachine", 2)
    template.resource_count_is("AWS::EC2::NatGateway", 0)
    for resource in template.find_resources("AWS::Batch::JobDefinition").values():
        properties = resource["Properties"]
        assert properties["PlatformCapabilities"] == ["FARGATE"]
        assert properties["RetryStrategy"]["Attempts"] == 1
        assert properties["ContainerProperties"]["Image"] == IMAGE
    for resource in template.find_resources("AWS::S3::Bucket").values():
        assert resource["DeletionPolicy"] == "Retain"
        assert "BucketEncryption" in resource["Properties"]


def test_workload_permissions_and_workflow(template):
    put_statements = []
    for resource in template.find_resources("AWS::IAM::Policy").values():
        for statement in resource["Properties"]["PolicyDocument"]["Statement"]:
            actions = statement["Action"]
            if isinstance(actions, str): actions = [actions]
            if "s3:PutObject" in actions:
                put_statements.append(json.dumps(statement))
                assert "approvals" not in json.dumps(statement)
                assert statement["Resource"] != "*"
    assert len(put_statements) == 2
    assert any("runs/*" in s for s in put_statements)
    assert any("scores/*" in s for s in put_statements)
    for resource in template.find_resources("AWS::StepFunctions::StateMachine").values():
        definition = json.dumps(resource["Properties"]["DefinitionString"])
        assert "submitJob.sync" in definition and "ValidateInput" in definition and "States.ALL" in definition
        assert "approve" not in definition


def test_reject_mutable_image():
    with pytest.raises(ValueError, match="immutable"):
        BatchMLStack(App(), "Bad", image_uri="repo:latest")

import json
import re

from aws_cdk import (CfnOutput, Duration, RemovalPolicy, Stack,
    aws_batch as batch, aws_ec2 as ec2, aws_iam as iam, aws_logs as logs,
    aws_s3 as s3, aws_stepfunctions as sfn)
from constructs import Construct


class BatchMLStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, *, image_uri: str, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        if not re.fullmatch(r"\d{12}\.dkr\.ecr\.[a-z0-9-]+\.amazonaws\.com/[a-z0-9/_-]+@sha256:[a-f0-9]{64}", image_uri):
            raise ValueError("image_uri must be an immutable private ECR image digest")
        bucket = s3.Bucket(self, "Artifacts", versioned=True, enforce_ssl=True,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED,
            removal_policy=RemovalPolicy.RETAIN)
        vpc = ec2.Vpc(self, "Network", max_azs=2, nat_gateways=0,
            subnet_configuration=[ec2.SubnetConfiguration(name="BatchPublic", subnet_type=ec2.SubnetType.PUBLIC)])
        security_group = ec2.SecurityGroup(self, "BatchSecurityGroup", vpc=vpc,
            description="No inbound; lab Fargate egress only", allow_all_outbound=True)
        environment = batch.CfnComputeEnvironment(self, "Compute", type="MANAGED", state="ENABLED",
            compute_resources=batch.CfnComputeEnvironment.ComputeResourcesProperty(
                type="FARGATE", maxv_cpus=4,
                subnets=[s.subnet_id for s in vpc.public_subnets], security_group_ids=[security_group.security_group_id]))
        queue = batch.CfnJobQueue(self, "Queue", priority=1, state="ENABLED",
            compute_environment_order=[batch.CfnJobQueue.ComputeEnvironmentOrderProperty(order=1, compute_environment=environment.ref)])
        job_logs = logs.LogGroup(self, "JobLogs", retention=logs.RetentionDays.ONE_MONTH, removal_policy=RemovalPolicy.RETAIN)
        execution = iam.Role(self, "ExecutionRole", assumed_by=iam.ServicePrincipal("ecs-tasks.amazonaws.com"))
        execution.add_to_policy(iam.PolicyStatement(actions=["ecr:GetAuthorizationToken"], resources=["*"]))
        registry, repository = image_uri.split("/", 1)
        account = registry.split(".")[0]
        region = registry.split(".")[3]
        repository = repository.split("@")[0]
        execution.add_to_policy(iam.PolicyStatement(actions=["ecr:BatchCheckLayerAvailability", "ecr:GetDownloadUrlForLayer", "ecr:BatchGetImage"],
            resources=[f"arn:{self.partition}:ecr:{region}:{account}:repository/{repository}"]))
        job_logs.grant_write(execution)
        for stage in ("train", "score"):
            role = iam.Role(self, f"{stage}Role", assumed_by=iam.ServicePrincipal("ecs-tasks.amazonaws.com"))
            read_prefixes = ["inputs/*"] + (["runs/*", "approvals/*"] if stage == "score" else [])
            role.add_to_policy(iam.PolicyStatement(actions=["s3:GetObject"], resources=[bucket.arn_for_objects(p) for p in read_prefixes]))
            write_prefix = "runs/*" if stage == "train" else "scores/*"
            role.add_to_policy(iam.PolicyStatement(actions=["s3:PutObject"], resources=[bucket.arn_for_objects(write_prefix)]))
            definition = batch.CfnJobDefinition(self, f"{stage}Job", type="container", platform_capabilities=["FARGATE"],
                retry_strategy=batch.CfnJobDefinition.RetryStrategyProperty(attempts=1),
                timeout=batch.CfnJobDefinition.TimeoutProperty(attempt_duration_seconds=1800),
                container_properties=batch.CfnJobDefinition.ContainerPropertiesProperty(
                    image=image_uri, execution_role_arn=execution.role_arn, job_role_arn=role.role_arn,
                    resource_requirements=[batch.CfnJobDefinition.ResourceRequirementProperty(type="VCPU", value="1"),
                        batch.CfnJobDefinition.ResourceRequirementProperty(type="MEMORY", value="2048")],
                    network_configuration=batch.CfnJobDefinition.NetworkConfigurationProperty(assign_public_ip="ENABLED"),
                    log_configuration=batch.CfnJobDefinition.LogConfigurationProperty(log_driver="awslogs", options={
                        "awslogs-group": job_logs.log_group_name, "awslogs-region": self.region, "awslogs-stream-prefix": stage})))
            workflow_role = iam.Role(self, f"{stage}WorkflowRole", assumed_by=iam.ServicePrincipal("states.amazonaws.com"))
            workflow_role.add_to_policy(iam.PolicyStatement(actions=["batch:SubmitJob"], resources=[definition.ref, queue.ref]))
            workflow_role.add_to_policy(iam.PolicyStatement(actions=["batch:DescribeJobs", "batch:TerminateJob"], resources=["*"]))
            workflow_role.add_to_policy(iam.PolicyStatement(actions=["events:PutTargets", "events:PutRule", "events:DescribeRule"],
                resources=[f"arn:{self.partition}:events:{self.region}:{self.account}:rule/StepFunctionsGetEventsForBatchJobsRule"]))
            arguments = ["python", "-m", "batch_ml.aws_runner", stage, "--bucket", bucket.bucket_name,
                "--input-key", "$.input_key", "--run-id", "$.run_id"]
            if stage == "score": arguments += ["--model-run-id", "$.model_run_id"]
            # JSONPath values are data, never shell interpolation.
            command = "States.Array(" + ", ".join(a if a.startswith("$.") else f"'{a}'" for a in arguments) + ")"
            required = ["input_key", "run_id"] + (["model_run_id"] if stage == "score" else [])
            checks = [{"Variable": f"$.{key}", "IsPresent": True} for key in required]
            checks += [{"Variable": f"$.{key}", "IsString": True} for key in required]
            state_definition = {"StartAt": "ValidateInput", "States": {
                "ValidateInput": {"Type": "Choice", "Choices": [{"And": checks, "Next": "RunJob"}], "Default": "InvalidInput"},
                "InvalidInput": {"Type": "Fail", "Error": "InvalidInput", "Cause": "Required input fields must be strings"},
                "RunJob": {"Type": "Task", "Resource": f"arn:{self.partition}:states:::batch:submitJob.sync",
                    "Parameters": {"JobName": f"batch-ml-{stage}", "JobDefinition": definition.ref,
                        "JobQueue": queue.ref, "ContainerOverrides": {"Command.$": command}},
                    "TimeoutSeconds": 2400, "Catch": [{"ErrorEquals": ["States.ALL"], "ResultPath": "$.failure", "Next": "Failed"}], "End": True},
                "Failed": {"Type": "Fail", "Error": "BatchJobFailed", "Cause": "Inspect Batch and CloudWatch logs; rerun with a fresh ID"}}}
            machine = sfn.CfnStateMachine(self, f"{stage}Workflow", role_arn=workflow_role.role_arn,
                state_machine_type="STANDARD", definition_string=self.to_json_string(state_definition))
            CfnOutput(self, f"{stage}WorkflowArn", value=machine.ref)
        CfnOutput(self, "ArtifactsBucket", value=bucket.bucket_name)

"""Synthesis only: image URI is required; this module never deploys."""
import os

from aws_cdk import App

from infra.stack import BatchMLStack

app = App(outdir=os.environ.get("CDK_OUTDIR", "cdk.out"))
image = app.node.try_get_context("image_uri") or os.environ.get("BATCH_ML_IMAGE_URI")
if not image:
    raise ValueError("Set BATCH_ML_IMAGE_URI to an ECR image digest before synthesis")
BatchMLStack(app, "BatchMLLab", image_uri=image)
app.synth()

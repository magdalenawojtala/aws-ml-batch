"""Make the optional project-local Node runtime available to CDK test discovery."""
import os
import shutil
from pathlib import Path


portable_node = Path(__file__).resolve().parents[1] / ".tools" / "node.exe"
if not shutil.which("node") and portable_node.is_file():
    os.environ.setdefault("JSII_NODE", str(portable_node))

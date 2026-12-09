"""Loads the two handlers under unique module names (both files are called handler.py)."""
import importlib.util
import os
import sys
import types

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "lambda", "shared"))

try:
    import boto3  # noqa: F401
    from botocore.exceptions import ClientError  # noqa: F401
except ImportError:  # keep the unit tests runnable without the AWS SDK installed
    boto3 = types.ModuleType("boto3")
    boto3.client = lambda *a, **k: None
    botocore = types.ModuleType("botocore")
    exceptions = types.ModuleType("botocore.exceptions")

    class ClientError(Exception):
        def __init__(self, response, operation_name):
            super().__init__(operation_name)
            self.response = response

    exceptions.ClientError = ClientError
    sys.modules.update({"boto3": boto3, "botocore": botocore, "botocore.exceptions": exceptions})


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, relative))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def client_error(code):
    from botocore.exceptions import ClientError as CE

    return CE({"Error": {"Code": code, "Message": code}}, "op")

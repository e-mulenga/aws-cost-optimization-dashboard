import glob
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def repo_files(suffixes=None):
    for path in glob.glob(os.path.join(ROOT, "**", "*"), recursive=True):
        if not os.path.isfile(path) or "__pycache__" in path or os.sep + "tests" + os.sep in path:
            continue
        if os.sep + ".build" + os.sep in path or path.endswith(".png"):
            continue
        if suffixes is None or path.endswith(suffixes):
            yield path


def read(*parts):
    with open(os.path.join(ROOT, *parts), errors="ignore") as handle:
        return handle.read()


def text_of(suffixes):
    out = []
    for path in repo_files(suffixes):
        with open(path, errors="ignore") as handle:
            out.append(handle.read())
    return "\n".join(out)


class PostureTests(unittest.TestCase):
    def test_no_landing_zone_resources_are_recreated(self):
        text = text_of((".tf",))
        for forbidden in (
            "aws_vpc", "aws_subnet", "aws_nat_gateway", "aws_vpc_endpoint", "aws_kms_key", "aws_kms_alias",
            "aws_cloudtrail", "aws_guardduty_detector", "aws_securityhub_account", "aws_ecr_repository",
            "aws_iam_openid_connect_provider", "aws_route53_zone", "aws_acm_certificate",
        ):
            self.assertNotIn(f'resource "{forbidden}"', text)

    def test_provider_file_not_versions_file(self):
        self.assertTrue(os.path.exists(os.path.join(ROOT, "provider.tf")))
        self.assertFalse(os.path.exists(os.path.join(ROOT, "versions.tf")))

    def test_landing_zone_contract_is_enforced(self):
        text = read("landing_zone.tf")
        self.assertIn("contract_schema_version", text)
        self.assertIn('default     = "2"', text)

    def test_only_approved_regions_are_configurable(self):
        variables = read("variables.tf")
        self.assertIn('contains(["af-south-1", "eu-west-1"]', variables)
        self.assertIn('var.billing_api_region == "us-east-1"', variables)
        for path in repo_files((".tf",)):
            with open(path) as handle:
                body = handle.read()
            for region in re.findall(r"\b(?:us|ap|ca|eu|me|sa)-[a-z]+-\d\b", body):
                self.assertIn(region, ("us-east-1", "af-south-1", "eu-west-1"), path)

    def test_us_east_1_appears_only_for_the_cost_explorer_endpoint(self):
        for path in repo_files((".tf", ".py", ".sh", ".tfvars", ".example")):
            with open(path) as handle:
                body = handle.read()
            if "us-east-1" in body:
                self.assertIn(os.path.basename(path), ("variables.tf", "handler.py", "common.tfvars"), path)

    def test_lambda_functions_never_modify_resources(self):
        for name in ("cost_collector", "waste_scanner"):
            with open(os.path.join(ROOT, "lambda", name, "handler.py")) as handle:
                body = handle.read()
            for verb in ("delete_", "terminate_", "release_address", "modify_", "stop_instances"):
                self.assertNotIn(verb, body, name)

    def test_iam_is_read_only_apart_from_report_writes(self):
        main = read("main.tf")
        for action in ('"ec2:Delete', '"ec2:Terminate', '"ec2:Release', '"s3:DeleteObject', '"iam:'):
            self.assertNotIn(action, main)

    def test_scan_and_collect_run_on_a_schedule(self):
        main = read("main.tf")
        self.assertIn("aws_cloudwatch_event_rule", main)
        self.assertIn("aws_lambda_permission", main)

    def test_no_account_ids_in_repo_text(self):
        for path in repo_files((".tf", ".md", ".yml", ".sh", ".json", ".tfvars", ".example", ".py")):
            with open(path, errors="ignore") as handle:
                self.assertIsNone(re.search(r"(?<![0-9])[0-9]{12}(?![0-9])", handle.read()), path)

    def test_only_terraform_is_referenced(self):
        banned = "to" + "fu"
        for path in repo_files():
            with open(path, errors="ignore") as handle:
                self.assertNotIn(banned, handle.read().lower(), path)


if __name__ == "__main__":
    unittest.main()

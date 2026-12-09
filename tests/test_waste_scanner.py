import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

from helpers import load

scanner = load("waste_scanner_handler", "lambda/waste_scanner/handler.py")
NOW = datetime(2026, 11, 25, tzinfo=timezone.utc)


class FakePaginator:
    def __init__(self, pages):
        self.pages = pages

    def paginate(self, **kwargs):
        return iter(self.pages)


class FakeEC2:
    def __init__(self):
        self.pages = {
            "describe_volumes": [{"Volumes": [{"VolumeId": "vol-1", "Size": 100, "VolumeType": "gp3"}]}],
            "describe_snapshots": [{"Snapshots": [
                {"SnapshotId": "snap-old", "VolumeSize": 50, "StartTime": NOW - timedelta(days=200)},
                {"SnapshotId": "snap-new", "VolumeSize": 10, "StartTime": NOW - timedelta(days=1)},
            ]}],
            "describe_instances": [{"Reservations": [{"Instances": [
                {"InstanceId": "i-old", "StateTransitionReason": "User initiated (2026-01-02 03:04:05 GMT)"},
                {"InstanceId": "i-recent", "StateTransitionReason": "User initiated (2026-11-20 03:04:05 GMT)"},
                {"InstanceId": "i-unknown", "StateTransitionReason": ""},
            ]}]}],
        }

    def get_paginator(self, name):
        return FakePaginator(self.pages[name])

    def describe_addresses(self):
        return {"Addresses": [
            {"AllocationId": "eipalloc-free", "PublicIp": "198.51.100.1"},
            {"AllocationId": "eipalloc-used", "AssociationId": "eipassoc-1"},
        ]}


class ScannerTests(unittest.TestCase):
    def test_stopped_since_parses_gmt_timestamp(self):
        self.assertEqual(
            scanner.stopped_since("User initiated (2026-01-02 03:04:05 GMT)"),
            datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc),
        )
        self.assertIsNone(scanner.stopped_since(""))
        self.assertIsNone(scanner.stopped_since(None))

    def test_scan_region_finds_only_waste(self):
        with mock.patch.object(scanner.boto3, "client", return_value=FakeEC2()):
            findings = scanner.scan_region("af-south-1", NOW - timedelta(days=90), NOW - timedelta(days=30))
        self.assertEqual([v["id"] for v in findings["unattachedVolumes"]], ["vol-1"])
        self.assertEqual([a["allocationId"] for a in findings["unassociatedAddresses"]], ["eipalloc-free"])
        self.assertEqual([s["id"] for s in findings["oldSnapshots"]], ["snap-old"])
        self.assertEqual([i["id"] for i in findings["longStoppedInstances"]], ["i-old"])

    def test_metrics_summarise_findings(self):
        with mock.patch.object(scanner.boto3, "client", return_value=FakeEC2()):
            findings = scanner.scan_region("af-south-1", NOW - timedelta(days=90), NOW - timedelta(days=30))
        metrics = scanner.to_metrics(findings)
        self.assertEqual(metrics["UnattachedVolumeGb"][0], 100)
        self.assertEqual(metrics["OldSnapshotGb"][0], 50)
        self.assertEqual(metrics["UnassociatedEipCount"][0], 1)

    def test_handler_scans_every_configured_region_and_writes_one_report(self):
        puts = []
        s3 = mock.Mock(put_object=lambda **kw: puts.append(kw))
        env = {"SCAN_REGIONS": "af-south-1, eu-west-1", "REPORT_BUCKET": "b", "REPORT_PREFIX": "reports/waste"}
        calls = []

        def client(name, **kw):
            calls.append((name, kw.get("region_name")))
            return s3 if name == "s3" else FakeEC2()

        with mock.patch.dict(os.environ, env), mock.patch.object(scanner.boto3, "client", side_effect=client), \
                mock.patch.object(scanner.emf, "emit") as emit:
            result = scanner.lambda_handler({}, None)
        self.assertEqual(result["regions"], ["af-south-1", "eu-west-1"])
        self.assertEqual([c for c in calls if c[0] == "ec2"], [("ec2", "af-south-1"), ("ec2", "eu-west-1")])
        self.assertEqual(len(puts), 1)
        self.assertEqual(emit.call_count, 2)


if __name__ == "__main__":
    unittest.main()

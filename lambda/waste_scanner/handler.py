"""Weekly waste scanner.

Looks for resources that cost money and are probably unused: unattached EBS volumes, unassociated Elastic IPs, old snapshots
and long-stopped instances. Writes a JSON report to S3 and emits per-Region metrics. It only reads; it never deletes.
"""
import json
import os
import re
from datetime import datetime, timedelta, timezone

import boto3

import emf

NAMESPACE = os.environ.get("METRICS_NAMESPACE", "CostOptimization")
STOPPED_AT = re.compile(r"\((\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) GMT\)")


def stopped_since(reason):
    """Parse the stop time from an instance StateTransitionReason such as 'User initiated (2026-01-02 03:04:05 GMT)'."""
    match = STOPPED_AT.search(reason or "")
    if not match:
        return None
    return datetime.strptime(match.group(1), "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)


def unattached_volumes(ec2):
    out = []
    for page in ec2.get_paginator("describe_volumes").paginate(Filters=[{"Name": "status", "Values": ["available"]}]):
        out.extend({"id": v["VolumeId"], "sizeGb": v["Size"], "type": v["VolumeType"]} for v in page["Volumes"])
    return out


def unassociated_addresses(ec2):
    return [
        {"allocationId": a.get("AllocationId", a.get("PublicIp"))}
        for a in ec2.describe_addresses()["Addresses"]
        if "AssociationId" not in a and "InstanceId" not in a and "NetworkInterfaceId" not in a
    ]


def old_snapshots(ec2, cutoff):
    out = []
    for page in ec2.get_paginator("describe_snapshots").paginate(OwnerIds=["self"]):
        out.extend(
            {"id": s["SnapshotId"], "sizeGb": s["VolumeSize"], "started": s["StartTime"].isoformat()}
            for s in page["Snapshots"]
            if s["StartTime"] < cutoff
        )
    return out


def long_stopped_instances(ec2, cutoff):
    out = []
    pages = ec2.get_paginator("describe_instances").paginate(
        Filters=[{"Name": "instance-state-name", "Values": ["stopped"]}]
    )
    for page in pages:
        for reservation in page["Reservations"]:
            for inst in reservation["Instances"]:
                since = stopped_since(inst.get("StateTransitionReason"))
                if since and since < cutoff:
                    out.append({"id": inst["InstanceId"], "stoppedSince": since.isoformat()})
    return out


def scan_region(region, snapshot_cutoff, instance_cutoff):
    ec2 = boto3.client("ec2", region_name=region)
    return {
        "unattachedVolumes": unattached_volumes(ec2),
        "unassociatedAddresses": unassociated_addresses(ec2),
        "oldSnapshots": old_snapshots(ec2, snapshot_cutoff),
        "longStoppedInstances": long_stopped_instances(ec2, instance_cutoff),
    }


def to_metrics(findings):
    return {
        "UnattachedVolumeCount": (len(findings["unattachedVolumes"]), "Count"),
        "UnattachedVolumeGb": (sum(v["sizeGb"] for v in findings["unattachedVolumes"]), "Gigabytes"),
        "UnassociatedEipCount": (len(findings["unassociatedAddresses"]), "Count"),
        "OldSnapshotCount": (len(findings["oldSnapshots"]), "Count"),
        "OldSnapshotGb": (sum(s["sizeGb"] for s in findings["oldSnapshots"]), "Gigabytes"),
        "LongStoppedInstanceCount": (len(findings["longStoppedInstances"]), "Count"),
    }


def lambda_handler(event, context):
    now = datetime.now(timezone.utc)
    snapshot_cutoff = now - timedelta(days=int(os.environ.get("SNAPSHOT_AGE_DAYS", "90")))
    instance_cutoff = now - timedelta(days=int(os.environ.get("STOPPED_INSTANCE_AGE_DAYS", "30")))
    regions = [r.strip() for r in os.environ["SCAN_REGIONS"].split(",") if r.strip()]

    report = {"generated": now.isoformat(), "regions": {}}
    for region in regions:
        findings = scan_region(region, snapshot_cutoff, instance_cutoff)
        report["regions"][region] = findings
        emf.emit(NAMESPACE, to_metrics(findings), {"Region": region})

    key = f"{os.environ['REPORT_PREFIX']}/{now:%Y/%m/%d}.json"
    boto3.client("s3").put_object(
        Bucket=os.environ["REPORT_BUCKET"],
        Key=key,
        Body=json.dumps(report).encode("utf-8"),
        ContentType="application/json",
    )
    return {"report": key, "regions": regions}

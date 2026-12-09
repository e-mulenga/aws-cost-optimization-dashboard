#!/usr/bin/env python3
"""Generate architecture/diagrams/*.png (pip install diagrams; needs graphviz `dot`).

Colour convention:
  blue  = consumed from the AWS Enterprise Landing Zone (read through remote state, never recreated)
  green = created by this repository (af-south-1)
  grey  = account-wide billing services and people
"""
import os

from diagrams import Cluster, Diagram, Edge
from diagrams.aws.compute import EC2, Lambda
from diagrams.aws.cost import Budgets, CostExplorer
from diagrams.aws.general import General
from diagrams.aws.integration import Eventbridge, SNS
from diagrams.aws.management import Cloudwatch
from diagrams.aws.security import IAM
from diagrams.aws.storage import S3
from diagrams.onprem.client import Users

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "architecture", "diagrams")
os.makedirs(OUT, exist_ok=True)
LZ = {"bgcolor": "#E8F0FE", "pencolor": "#1A73E8", "style": "rounded", "fontsize": "13"}
NEW = {"bgcolor": "#E6F4EA", "pencolor": "#188038", "style": "rounded", "fontsize": "13"}
BILL = {"bgcolor": "#F1F3F4", "pencolor": "#5F6368", "style": "rounded", "fontsize": "13"}
G = {"fontsize": "20", "pad": "0.5", "nodesep": "0.6", "ranksep": "0.9"}


def d(name, title, direction="LR"):
    return Diagram(title, filename=os.path.join(OUT, name), show=False, direction=direction, graph_attr=G, outformat="png")


with d("executive-architecture", "Cost optimization dashboard - executive view"):
    people = Users("FinOps and\nengineering")
    with Cluster("Billing (account-wide)", graph_attr=BILL):
        ce = CostExplorer("Cost Explorer")
        bud = Budgets("AWS Budgets +\nAnomaly Detection")
    with Cluster("af-south-1 (this repository)", graph_attr=NEW):
        fn = Lambda("Daily collector +\nweekly waste scanner")
        dash = Cloudwatch("Dashboard + alarms")
        topic = SNS("Cost alerts")
    ce >> fn >> dash
    bud >> topic
    dash >> topic >> people
    dash >> people

with d("landing-zone-integration", "Landing Zone integration: consumed vs created", direction="TB"):
    with Cluster("Landing Zone (consumed - never recreated)", graph_attr=LZ):
        state = S3("Remote state\n(contract v2)")
        keys = General("key_strategy,\nshared_kms_keys.s3")
        topic = SNS("Platform alerts topic")
    with Cluster("This repository", graph_attr=NEW):
        stack = General("Terraform stack")
        bucket = S3("Report bucket")
        fn = Lambda("Collectors")
        dash = Cloudwatch("Dashboard + alarms")
    state >> stack
    keys >> Edge(style="dotted") >> bucket
    stack >> [bucket, fn, dash]
    dash >> Edge(style="dotted") >> topic

with d("data-flow", "Data flow"):
    sched = Eventbridge("Schedules\n(daily, weekly)")
    cost = Lambda("Cost collector")
    waste = Lambda("Waste scanner")
    ce = CostExplorer("Cost Explorer API")
    ec2 = EC2("EC2 describe\n(af-south-1, eu-west-1)")
    s3 = S3("Report bucket")
    cw = Cloudwatch("Metrics (EMF)\n+ dashboard")
    sched >> [cost, waste]
    cost >> ce
    waste >> ec2
    cost >> [s3, cw]
    waste >> [s3, cw]

with d("alerting-flow", "Alerting"):
    bud = Budgets("Budget\n80% / 100% / forecast")
    anom = Budgets("Anomaly subscription")
    alarm = Cloudwatch("Alarms")
    own = SNS("Cost alerts topic")
    lz = SNS("Landing Zone\nplatform topic")
    people = Users("Operations")
    bud >> own
    anom >> own
    alarm >> [own, lz]
    own >> people
    lz >> people

with d("regional-placement", "Where each part runs", direction="TB"):
    with Cluster("af-south-1 (Cape Town)", graph_attr=NEW):
        fn = Lambda("Collectors")
        s3 = S3("Reports")
        cw = Cloudwatch("Dashboard")
    with Cluster("eu-west-1 (read-only scan target)", graph_attr=LZ):
        ec2eu = EC2("EC2 describe calls")
    with Cluster("Billing endpoint (us-east-1): no resources created", graph_attr=BILL):
        ce = CostExplorer("Cost Explorer API")
        bud = Budgets("Budgets,\nAnomaly Detection")
    fn >> Edge(label="GetCostAndUsage") >> ce
    fn >> Edge(label="Describe*") >> ec2eu
    fn >> s3
    fn >> cw

with d("iam-trust", "Roles and trust", direction="TB"):
    with Cluster("This repository", graph_attr=NEW):
        r1 = IAM("cost-collector role")
        r2 = IAM("waste-scanner role")
    with Cluster("Permissions", graph_attr=BILL):
        p1 = General("ce:GetCostAndUsage,\nce:GetCostForecast,\ns3:PutObject (cost/)")
        p2 = General("ec2:Describe* (4 actions),\ns3:PutObject (waste/)")
    r1 >> p1
    r2 >> p2

with d("threat-model", "Threat model: trust boundaries", direction="TB"):
    with Cluster("Inputs (trusted AWS APIs)", graph_attr=BILL):
        ce = CostExplorer("Cost data")
        ec2 = EC2("Resource inventory")
    with Cluster("Controls", graph_attr=NEW):
        fn = Lambda("Read-only functions")
        s3 = S3("Private, versioned,\nTLS-only bucket")
        iam = IAM("No delete or modify\npermissions")
    people = Users("Readers")
    ce >> fn
    ec2 >> fn
    iam - Edge(style="dotted") - fn
    fn >> s3 >> people

with d("delivery-flow", "Delivery: from commit to dashboard"):
    from diagrams.onprem.ci import GithubActions
    from diagrams.onprem.vcs import Github

    gh = Github("Repository")
    ci = GithubActions("CI: fmt, validate,\ntests, tfsec, checkov,\ntrivy, gitleaks, bandit")
    with Cluster("Operator", graph_attr=BILL):
        tf = General("scripts/tf.sh\nplan, apply")
    with Cluster("Landing Zone", graph_attr=LZ):
        state = S3("Remote state")
    dash = Cloudwatch("Dashboard")
    gh >> ci
    gh >> tf
    state >> tf
    tf >> dash

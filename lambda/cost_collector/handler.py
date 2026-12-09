"""Daily cost collector.

Reads yesterday's cost by service, month-to-date spend and the month-end forecast from Cost Explorer, compares them with the
monthly budget, writes a JSON report to S3 and emits CloudWatch metrics (Embedded Metric Format).

The Cost Explorer API has a single endpoint (us-east-1); the function itself runs in the stack's Region.
"""
import json
import os
from datetime import date, timedelta

import boto3
from botocore.exceptions import ClientError

import emf

NAMESPACE = os.environ.get("METRICS_NAMESPACE", "CostOptimization")


def month_bounds(today):
    """Return (first day of this month, first day of next month)."""
    start = today.replace(day=1)
    nxt = (start + timedelta(days=32)).replace(day=1)
    return start, nxt


def summarize_groups(groups, top_n):
    """Collapse Cost Explorer groups into the top_n services by cost plus an Other bucket."""
    rows = sorted(
        ({"service": g["Keys"][0], "cost": float(g["Metrics"]["UnblendedCost"]["Amount"])} for g in groups),
        key=lambda r: r["cost"],
        reverse=True,
    )
    rows = [r for r in rows if r["cost"] > 0]
    top, rest = rows[:top_n], rows[top_n:]
    if rest:
        top.append({"service": "Other", "cost": round(sum(r["cost"] for r in rest), 6)})
    return top


def percent_of(value, budget):
    return 0.0 if budget <= 0 else round(value / budget * 100, 2)


def _daily_groups(ce, start, end):
    groups, token = [], None
    while True:
        kwargs = {
            "TimePeriod": {"Start": start.isoformat(), "End": end.isoformat()},
            "Granularity": "DAILY",
            "Metrics": ["UnblendedCost"],
            "GroupBy": [{"Type": "DIMENSION", "Key": "SERVICE"}],
        }
        if token:
            kwargs["NextPageToken"] = token
        resp = ce.get_cost_and_usage(**kwargs)
        for day in resp["ResultsByTime"]:
            groups.extend(day["Groups"])
        token = resp.get("NextPageToken")
        if not token:
            return groups


def _month_to_date(ce, month_start, today):
    if today <= month_start:
        return 0.0  # first day of the month: no complete day yet
    resp = ce.get_cost_and_usage(
        TimePeriod={"Start": month_start.isoformat(), "End": today.isoformat()},
        Granularity="MONTHLY",
        Metrics=["UnblendedCost"],
    )
    return sum(float(r["Total"]["UnblendedCost"]["Amount"]) for r in resp["ResultsByTime"])


def _forecast_remaining(ce, today, next_month):
    try:
        resp = ce.get_cost_forecast(
            TimePeriod={"Start": today.isoformat(), "End": next_month.isoformat()},
            Metric="UNBLENDED_COST",
            Granularity="MONTHLY",
        )
        return float(resp["Total"]["Amount"])
    except ClientError as err:
        # Cost Explorer returns DataUnavailableException when the account has too little history to forecast.
        if err.response["Error"]["Code"] in ("DataUnavailableException", "BillingViewHealthStatusException"):
            return None
        raise


def lambda_handler(event, context):
    today = date.today()
    month_start, next_month = month_bounds(today)
    budget = float(os.environ["MONTHLY_BUDGET_USD"])
    top_n = int(os.environ.get("TOP_SERVICES", "8"))

    ce = boto3.client("ce", region_name=os.environ.get("CE_ENDPOINT_REGION", "us-east-1"))
    yesterday = today - timedelta(days=1)

    services = summarize_groups(_daily_groups(ce, yesterday, today), top_n)
    mtd = _month_to_date(ce, month_start, today)
    remaining = _forecast_remaining(ce, today, next_month)
    forecast = None if remaining is None else mtd + remaining

    metrics = {
        "MonthToDateCost": (round(mtd, 2), "None"),
        "MonthlyBudget": (budget, "None"),
        "BudgetUtilizationPercent": (percent_of(mtd, budget), "Percent"),
    }
    if forecast is not None:
        metrics["ForecastMonthEndCost"] = (round(forecast, 2), "None")
        metrics["ForecastBudgetPercent"] = (percent_of(forecast, budget), "Percent")
    emf.emit(NAMESPACE, metrics)
    for row in services:
        emf.emit(NAMESPACE, {"DailyCost": (round(row["cost"], 4), "None")}, {"Service": row["service"]})

    report = {
        "date": yesterday.isoformat(),
        "currency": "USD",
        "monthToDate": round(mtd, 2),
        "forecastMonthEnd": None if forecast is None else round(forecast, 2),
        "monthlyBudget": budget,
        "topServices": services,
    }
    key = f"{os.environ['REPORT_PREFIX']}/{today:%Y/%m/%d}.json"
    boto3.client("s3").put_object(
        Bucket=os.environ["REPORT_BUCKET"],
        Key=key,
        Body=json.dumps(report).encode("utf-8"),
        ContentType="application/json",
    )
    return {"report": key, "monthToDate": report["monthToDate"], "forecastMonthEnd": report["forecastMonthEnd"]}

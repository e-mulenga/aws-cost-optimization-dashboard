import os
import unittest
from datetime import date
from unittest import mock

from helpers import client_error, load

collector = load("cost_collector_handler", "lambda/cost_collector/handler.py")


def group(service, amount):
    return {"Keys": [service], "Metrics": {"UnblendedCost": {"Amount": str(amount), "Unit": "USD"}}}


class FakeCE:
    def __init__(self, mtd="40.0", forecast="60.0", forecast_error=None):
        self.mtd, self.forecast, self.forecast_error = mtd, forecast, forecast_error
        self.calls = []

    def get_cost_and_usage(self, **kwargs):
        self.calls.append(kwargs)
        if "GroupBy" in kwargs:
            groups = [group("Amazon S3", 1), group("AWS Lambda", 0), group("Amazon EC2", 9), group("Amazon RDS", 5)]
            return {"ResultsByTime": [{"Groups": groups}]}
        return {"ResultsByTime": [{"Total": {"UnblendedCost": {"Amount": self.mtd}}}]}

    def get_cost_forecast(self, **kwargs):
        if self.forecast_error:
            raise client_error(self.forecast_error)
        return {"Total": {"Amount": self.forecast}}


class FakeS3:
    def __init__(self):
        self.puts = []

    def put_object(self, **kwargs):
        self.puts.append(kwargs)


ENV = {"MONTHLY_BUDGET_USD": "100", "REPORT_BUCKET": "bucket", "REPORT_PREFIX": "reports/cost", "TOP_SERVICES": "2"}


class CollectorTests(unittest.TestCase):
    def test_month_bounds(self):
        self.assertEqual(collector.month_bounds(date(2026, 11, 25)), (date(2026, 11, 1), date(2026, 12, 1)))
        self.assertEqual(collector.month_bounds(date(2026, 12, 31)), (date(2026, 12, 1), date(2027, 1, 1)))

    def test_summarize_groups_keeps_top_n_and_groups_the_rest(self):
        rows = collector.summarize_groups([group("a", 1), group("b", 9), group("c", 5), group("d", 2), group("z", 0)], 2)
        self.assertEqual([r["service"] for r in rows], ["b", "c", "Other"])
        self.assertAlmostEqual(rows[-1]["cost"], 3.0)

    def test_percent_of_handles_zero_budget(self):
        self.assertEqual(collector.percent_of(50, 0), 0.0)
        self.assertEqual(collector.percent_of(50, 200), 25.0)

    def run_handler(self, ce, today=date(2026, 11, 25)):
        s3 = FakeS3()
        clients = {"ce": ce, "s3": s3}
        with mock.patch.dict(os.environ, ENV), \
                mock.patch.object(collector.boto3, "client", side_effect=lambda name, **kw: clients[name]), \
                mock.patch.object(collector, "date") as fake_date, \
                mock.patch.object(collector.emf, "emit") as emit:
            fake_date.today.return_value = today
            result = collector.lambda_handler({}, None)
        return result, s3, emit

    def test_forecast_and_report(self):
        result, s3, emit = self.run_handler(FakeCE())
        self.assertEqual(result["monthToDate"], 40.0)
        self.assertEqual(result["forecastMonthEnd"], 100.0)
        self.assertEqual(s3.puts[0]["Key"], "reports/cost/2026/11/25.json")
        first = emit.call_args_list[0].args[1]
        self.assertEqual(first["BudgetUtilizationPercent"][0], 40.0)
        self.assertEqual(first["ForecastBudgetPercent"][0], 100.0)
        services = [c.args[2]["Service"] for c in emit.call_args_list[1:]]
        self.assertEqual(services, ["Amazon EC2", "Amazon RDS", "Other"])

    def test_missing_forecast_data_is_not_an_error(self):
        result, _, emit = self.run_handler(FakeCE(forecast_error="DataUnavailableException"))
        self.assertIsNone(result["forecastMonthEnd"])
        self.assertNotIn("ForecastMonthEndCost", emit.call_args_list[0].args[1])

    def test_other_forecast_errors_propagate(self):
        with self.assertRaises(Exception):
            self.run_handler(FakeCE(forecast_error="AccessDeniedException"))

    def test_first_day_of_month_skips_month_to_date_query(self):
        ce = FakeCE()
        result, _, _ = self.run_handler(ce, today=date(2026, 12, 1))
        self.assertEqual(result["monthToDate"], 0.0)
        self.assertEqual(sum(1 for c in ce.calls if "GroupBy" not in c), 0)


if __name__ == "__main__":
    unittest.main()

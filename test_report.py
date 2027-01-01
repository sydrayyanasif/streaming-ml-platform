"""Verify the published chart against the CSV. Run directly to refresh its values."""

import ast
import json
import re
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

REPORT = Path("docs/benchmark.html")
VALUES = re.compile(r"(const \[labels, results\] = )(\[.*?\])(,\s*select =)", re.S)


def chart():
    df = pd.read_csv("docs/benchmark.csv")
    table = df.set_index("policy")[["MAE", "P95", "early_MAE", "late_MAE"]]
    if not np.isfinite(table.values).all():
        raise ValueError("Incomplete benchmark")
    return list(table.index), table.round(6).values.tolist()


class ReportTests(unittest.TestCase):
    def test_report_matches_csv(self):
        html = REPORT.read_text("utf8")
        labels, values = ast.literal_eval(VALUES.search(html)[2])
        expected, metrics = chart()
        self.assertEqual(labels, expected)
        self.assertEqual(html.count("<option "), len(metrics[0]))
        np.testing.assert_allclose(values, metrics, rtol=0, atol=1e-7)


if __name__ == "__main__":
    html, count = VALUES.subn(
        lambda m: m[1] + json.dumps(chart()) + m[3], REPORT.read_text("utf8")
    )
    if count != 1:
        raise ValueError("Expected one benchmark chart")
    REPORT.write_text(html, encoding="utf8", newline="\n")

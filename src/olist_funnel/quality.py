"""Run the data-quality checks defined in SQL (the staging.quality_checks view)."""

from __future__ import annotations

from dataclasses import dataclass

import psycopg

QUALITY_QUERY = """
SELECT check_name, severity, failing_rows
FROM staging.quality_checks
ORDER BY severity, check_name
"""


@dataclass(frozen=True)
class CheckResult:
    name: str
    severity: str  # 'error' blocks the pipeline, 'warn' is reported only
    failing_rows: int

    @property
    def passed(self) -> bool:
        return self.failing_rows == 0

    @property
    def status(self) -> str:
        if self.passed:
            return "PASS"
        return "FAIL" if self.severity == "error" else "WARN"


def run_quality_checks(conn: psycopg.Connection) -> list[CheckResult]:
    rows = conn.execute(QUALITY_QUERY).fetchall()
    return [CheckResult(name, severity, int(failing)) for name, severity, failing in rows]


def failed_errors(results: list[CheckResult]) -> list[CheckResult]:
    return [r for r in results if r.severity == "error" and not r.passed]


def format_results(results: list[CheckResult]) -> str:
    """Plain-text table: one line per check with PASS / WARN / FAIL."""
    return "\n".join(f"  {r.status}  {r.name:<48} {r.failing_rows:>7,} rows" for r in results)

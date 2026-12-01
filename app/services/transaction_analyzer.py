"""Transaction file analysis.

Reads a CSV or Excel file of transactions and reports volume, amount
distribution, suspicious patterns, timing and concentration metrics.

Unlike the document and face analysers, this one does real work: the
statistics below are computed from whatever file the user uploads.
"""

from pathlib import Path
from typing import Any

import pandas as pd


class TransactionAnalyzer:
    """Compute risk metrics over an uploaded transaction file."""

    AMOUNT_HINTS = ("amount", "value", "amt", "transaction_amount", "txn_amount")
    DATE_HINTS = ("date", "timestamp", "created_at", "txn_date", "time")
    CUSTOMER_HINTS = ("customer", "user", "payer", "vpa", "customer_id")
    STATUS_HINTS = ("status", "state", "txn_status")
    REFUND_HINTS = ("refund", "refunded", "is_refund")

    @classmethod
    def _find_column(cls, columns: list[str], hints: tuple[str, ...]) -> str | None:
        lowered = {c.lower().strip(): c for c in columns}
        for hint in hints:
            for lower, original in lowered.items():
                if hint in lower:
                    return original
        return None

    @classmethod
    def analyze(cls, path: Path, ext: str) -> dict[str, Any]:
        if ext in (".xlsx", ".xls"):
            frame = pd.read_excel(path)
        else:
            frame = pd.read_csv(path, sep=None, engine="python")

        frame.columns = [str(c).strip() for c in frame.columns]
        columns = list(frame.columns)
        total = int(len(frame))

        amount_col = cls._find_column(columns, cls.AMOUNT_HINTS)
        date_col = cls._find_column(columns, cls.DATE_HINTS)
        customer_col = cls._find_column(columns, cls.CUSTOMER_HINTS)
        status_col = cls._find_column(columns, cls.STATUS_HINTS)

        amounts = None
        missing_amount_rows = None
        if amount_col:
            numeric = pd.to_numeric(
                frame[amount_col].astype(str).str.replace(r"[^0-9.\-]", "", regex=True),
                errors="coerce",
            )
            missing_amount_rows = int(numeric.isna().sum())
            amounts = numeric.dropna()
            if amounts.empty:
                amounts = None

        file_summary = {
            "total_transactions": total,
            "columns": columns,
            "amount_column_detected": amount_col is not None,
            "date_column_detected": date_col is not None,
            "missing_amount_rows": missing_amount_rows,
        }

        risk_flags: list[str] = []
        if not amount_col:
            risk_flags.append("No amount column detected - volume analysis unavailable")
        if missing_amount_rows:
            risk_flags.append(f"{missing_amount_rows} rows missing a usable amount")

        amount_analysis = cls._amount_analysis(amounts, risk_flags)
        volume_analysis, daily = cls._volume_analysis(frame, date_col)
        time_series = cls._time_series(frame, date_col, risk_flags)
        suspicious = cls._suspicious_patterns(amounts, daily, risk_flags)
        concentration = cls._customer_concentration(frame, customer_col, risk_flags)
        refunds = cls._refund_analysis(frame, status_col, amounts, risk_flags)

        return {
            "file_summary": file_summary,
            "volume_analysis": volume_analysis,
            "amount_analysis": amount_analysis,
            "risk_flags": risk_flags,
            "suspicious_patterns": suspicious,
            "time_series": time_series,
            "customer_concentration": concentration,
            "refund_analysis": refunds,
        }

    @staticmethod
    def _amount_analysis(amounts, risk_flags: list[str]) -> dict[str, Any]:
        if amounts is None or amounts.empty:
            return {"available": False}

        total_volume = float(amounts.sum())
        avg = float(amounts.mean())
        median = float(amounts.median())
        std_dev = float(amounts.std()) if len(amounts) > 1 else 0.0
        p95 = float(amounts.quantile(0.95))
        p99 = float(amounts.quantile(0.99))

        if median > 0 and avg > median * 5:
            risk_flags.append(
                "Average transaction far exceeds median - possible outliers or structuring"
            )

        return {
            "available": True,
            "total_volume": round(total_volume, 2),
            "avg_transaction": round(avg, 2),
            "median_transaction": round(median, 2),
            "max_transaction": round(float(amounts.max()), 2),
            "min_transaction": round(float(amounts.min()), 2),
            "std_dev": round(std_dev, 2),
            "transaction_count": int(len(amounts)),
            "percentile_95": round(p95, 2),
            "percentile_99": round(p99, 2),
        }

    @staticmethod
    def _volume_analysis(frame, date_col) -> tuple[dict[str, Any], Any]:
        if not date_col:
            return {"available": False}, None

        dates = pd.to_datetime(frame[date_col], errors="coerce").dropna()
        if dates.empty:
            return {"available": False}, None

        daily = dates.dt.date.value_counts().sort_index()
        if daily.empty:
            return {"available": False}, None

        peak_day = daily.idxmax()
        return (
            {
                "available": True,
                "date_range": {
                    "start": str(daily.index.min()),
                    "end": str(daily.index.max()),
                },
                "total_days": int(len(daily)),
                "avg_daily_transactions": round(float(daily.mean()), 2),
                "max_daily_transactions": int(daily.max()),
                "min_daily_transactions": int(daily.min()),
                "peak_day": str(peak_day),
                "days_with_zero_txns": 0,
            },
            daily,
        )

    @staticmethod
    def _time_series(frame, date_col, risk_flags: list[str]) -> dict[str, Any]:
        if not date_col:
            return {"available": False}

        dates = pd.to_datetime(frame[date_col], errors="coerce").dropna()
        if dates.empty:
            return {"available": False}

        hours = dates.dt.hour
        counts = hours.value_counts()
        peak_hour = int(counts.idxmax())
        peak_volume = int(counts.max())

        # 23:00-05:59 is treated as off-hours.
        off_hours = ((hours >= 23) | (hours < 6)).sum()
        off_pct = round(float(off_hours) / float(len(hours)) * 100, 2)
        off_hours_flag = off_pct > 25.0

        if off_hours_flag:
            risk_flags.append(
                f"{off_pct}% of transactions occur outside business hours"
            )

        return {
            "available": True,
            "off_hours_percentage": off_pct,
            "peak_hour": peak_hour,
            "peak_hour_volume": peak_volume,
            "off_hours_flag": off_hours_flag,
        }

    @staticmethod
    def _suspicious_patterns(amounts, daily, risk_flags: list[str]) -> dict[str, Any]:
        if amounts is None or amounts.empty:
            empty = {"flag": False}
            return {
                "round_amount_concentration": dict(empty),
                "duplicate_amounts": dict(empty),
                "rapid_fire": dict(empty),
            }

        rounded = amounts[amounts % 100 == 0]
        round_pct = round(float(len(rounded)) / float(len(amounts)) * 100, 2)
        round_flag = round_pct > 40.0
        if round_flag:
            risk_flags.append(
                f"{round_pct}% of transactions are round hundreds - possible structuring"
            )

        counts = amounts.value_counts()
        max_repeats = int(counts.max()) if not counts.empty else 0
        dup_count = int((counts > 3).sum())
        dup_flag = max_repeats > 5
        if dup_flag:
            risk_flags.append(
                f"Repeated identical amounts detected (max {max_repeats} occurrences)"
            )

        rapid_flag = False
        rapid_count = 0
        if daily is not None and not daily.empty:
            rapid_count = int((daily > daily.mean() * 3).sum())
            rapid_flag = rapid_count > 0
            if rapid_flag:
                risk_flags.append(
                    f"{rapid_count} day(s) show transaction volume above 3x the daily average"
                )

        return {
            "round_amount_concentration": {
                "flag": round_flag,
                "percentage": round_pct,
                "count": int(len(rounded)),
                "description": "Share of transactions on round-hundred amounts",
            },
            "duplicate_amounts": {
                "flag": dup_flag,
                "max_repeats": max_repeats,
                "count": dup_count,
                "description": "Identical amounts appearing repeatedly",
            },
            "rapid_fire": {
                "flag": rapid_flag,
                "count": rapid_count,
                "description": "Days with abnormal transaction bursts",
            },
        }

    @staticmethod
    def _customer_concentration(frame, customer_col, risk_flags: list[str]) -> dict[str, Any]:
        if not customer_col:
            return {"available": False}

        customers = frame[customer_col].dropna()
        if customers.empty:
            return {"available": False}

        counts = customers.value_counts()
        total = int(counts.sum())
        unique = int(len(counts))

        top_1 = round(float(counts.iloc[0]) / total * 100, 2)
        top_5 = round(float(counts.iloc[:5].sum()) / total * 100, 2)

        if top_5 > 80.0:
            risk = "high"
        elif top_5 > 60.0:
            risk = "medium"
        else:
            risk = "low"

        if risk == "high":
            risk_flags.append(
                f"Top 5 customers account for {top_5}% of transactions - high concentration"
            )

        return {
            "available": True,
            "unique_customers": unique,
            "top_5_customer_percentage": top_5,
            "top_1_customer_percentage": top_1,
            "concentration_flag": risk == "high",
            "concentration_risk": risk,
        }

    @staticmethod
    def _refund_analysis(frame, status_col, amounts, risk_flags: list[str]) -> dict[str, Any]:
        if not status_col:
            return {"available": False}

        statuses = frame[status_col].astype(str).str.lower()
        refund_mask = statuses.str.contains("refund|reversal|chargeback", regex=True, na=False)
        refund_count = int(refund_mask.sum())

        if refund_count == 0:
            return {
                "available": True,
                "refund_count": 0,
                "refund_percentage": 0.0,
                "refund_total_amount": 0.0,
                "refund_risk": "low",
                "refund_flag": False,
            }

        total = int(len(frame))
        refund_pct = round(refund_count / total * 100, 2) if total else 0.0

        refund_total = 0.0
        if amounts is not None and len(amounts) == len(frame):
            refund_total = round(float(amounts[refund_mask].sum()), 2)

        if refund_pct > 15.0:
            risk = "high"
        elif refund_pct > 5.0:
            risk = "medium"
        else:
            risk = "low"

        if risk == "high":
            risk_flags.append(f"Refund rate of {refund_pct}% is above the expected range")

        return {
            "available": True,
            "refund_count": refund_count,
            "refund_percentage": refund_pct,
            "refund_total_amount": refund_total,
            "refund_risk": risk,
            "refund_flag": risk == "high",
        }

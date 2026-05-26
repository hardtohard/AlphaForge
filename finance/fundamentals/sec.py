from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass


CIK_BY_SYMBOL = {
    "AAPL": "0000320193",
    "MSFT": "0000789019",
    "NVDA": "0001045810",
    "TSLA": "0001318605",
    "GOOGL": "0001652044",
    "META": "0001326801",
    "AMZN": "0001018724",
}


@dataclass
class SECMetricBundle:
    metrics: dict[str, float]
    events: list[dict[str, str]]
    warnings: list[str]
    source_detail: str
    audit: dict


class SECFundamentalsClient:
    def __init__(self, timeout: int = 10) -> None:
        self.timeout = timeout

    def fetch_metrics(self, symbol: str, price: float | None = None) -> SECMetricBundle:
        cik = CIK_BY_SYMBOL.get(symbol.upper())
        if not cik:
            return SECMetricBundle({}, [], [f"{symbol} 没有配置 SEC CIK，财报数据不可用。"], "SEC CIK missing", {})

        url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "AlphaForgeLocal/0.1 contact=local@example.com",
                "Accept": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))

        facts = payload.get("facts", {})
        us_gaap = facts.get("us-gaap", {})
        dei = facts.get("dei", {})

        revenue_latest, revenue_previous, filed = self._latest_two_annual(
            us_gaap,
            ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"],
        )
        gross_profit, _, _ = self._latest_two_annual(us_gaap, ["GrossProfit"])
        net_income, _, _ = self._latest_two_annual(us_gaap, ["NetIncomeLoss"])
        operating_cash_flow, _, _ = self._latest_two_annual(
            us_gaap, ["NetCashProvidedByUsedInOperatingActivities"]
        )
        capex, _, _ = self._latest_two_annual(
            us_gaap, ["PaymentsToAcquirePropertyPlantAndEquipment"]
        )
        liabilities, _, _ = self._latest_two_instant(us_gaap, ["Liabilities"])
        equity, _, _ = self._latest_two_instant(
            us_gaap, ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"]
        )
        shares = self._latest_instant(dei, ["EntityCommonStockSharesOutstanding"])

        warnings: list[str] = []
        metrics: dict[str, float] = {
            "sentiment": 0.5,
            "short_interest": 0.0,
            "institutional_flow_20d": 0.0,
            "earnings_revision_3m": 0.0,
        }
        warnings.append("情绪、空头比例、机构资金流和盈利预期修正尚未接入真实供应商，当前按中性处理。")

        if revenue_latest and revenue_latest > 0:
            metrics["revenue_growth_yoy"] = (
                revenue_latest / revenue_previous - 1 if revenue_previous and revenue_previous > 0 else 0.0
            )
            metrics["gross_margin"] = gross_profit / revenue_latest if gross_profit else 0.0
            if operating_cash_flow is not None:
                free_cash_flow = operating_cash_flow - abs(capex or 0.0)
                metrics["free_cash_flow_margin"] = free_cash_flow / revenue_latest
            else:
                metrics["free_cash_flow_margin"] = 0.0
                warnings.append("SEC 未取得经营现金流，现金流率按 0 处理。")
            metrics["ps"] = (price * shares / revenue_latest) if price and shares else 0.0
        else:
            warnings.append("SEC 未取得可用收入数据，估值和质量指标降级。")

        metrics["debt_to_equity"] = liabilities / equity if liabilities and equity and equity > 0 else 0.0
        metrics["pe_fwd"] = (price * shares / net_income) if price and shares and net_income and net_income > 0 else 0.0

        if not shares:
            warnings.append("SEC 未取得普通股股数，PE/PS 可能不可用。")
        if metrics.get("pe_fwd", 0.0) == 0.0:
            warnings.append("PE 使用 SEC 年报净利润估算失败，当前不做估值倍数推断。")

        events = []
        if filed:
            events.append({"date": filed, "title": "SEC companyfacts 最新年报数据已接入", "impact": "fundamental"})
        events.append({"date": "live", "title": "情绪、空头和机构资金流暂未接入真实供应商，按中性处理", "impact": "data_gap"})

        audit = {
            "cik": cik,
            "latest_filing_date": filed,
            "facts": [
                {"label": "Revenue latest", "value": revenue_latest, "unit": "USD"},
                {"label": "Revenue previous", "value": revenue_previous, "unit": "USD"},
                {"label": "Gross profit", "value": gross_profit, "unit": "USD"},
                {"label": "Net income", "value": net_income, "unit": "USD"},
                {"label": "Operating cash flow", "value": operating_cash_flow, "unit": "USD"},
                {"label": "Capital expenditure", "value": capex, "unit": "USD"},
                {"label": "Liabilities", "value": liabilities, "unit": "USD"},
                {"label": "Equity", "value": equity, "unit": "USD"},
                {"label": "Shares outstanding", "value": shares, "unit": "shares"},
            ],
            "derived": [
                {"metric": key, "value": value}
                for key, value in metrics.items()
                if key
                not in {
                    "sentiment",
                    "short_interest",
                    "institutional_flow_20d",
                    "earnings_revision_3m",
                }
            ],
        }

        return SECMetricBundle(metrics, events, warnings, f"SEC companyfacts CIK{cik}", audit)

    def _latest_two_annual(self, facts: dict, tags: list[str]) -> tuple[float | None, float | None, str | None]:
        entries = self._entries(facts, tags, units=("USD",))
        annual = [entry for entry in entries if entry.get("fp") == "FY" and entry.get("form") in {"10-K", "20-F", "40-F"}]
        annual = sorted(annual, key=lambda item: (item.get("end", ""), item.get("filed", "")), reverse=True)
        if not annual:
            return None, None, None
        latest = float(annual[0]["val"])
        previous = float(annual[1]["val"]) if len(annual) > 1 else None
        return latest, previous, annual[0].get("filed")

    def _latest_two_instant(self, facts: dict, tags: list[str]) -> tuple[float | None, float | None, str | None]:
        entries = sorted(
            self._entries(facts, tags, units=("USD",)),
            key=lambda item: (item.get("end", ""), item.get("filed", "")),
            reverse=True,
        )
        if not entries:
            return None, None, None
        latest = float(entries[0]["val"])
        previous = float(entries[1]["val"]) if len(entries) > 1 else None
        return latest, previous, entries[0].get("filed")

    def _latest_instant(self, facts: dict, tags: list[str]) -> float | None:
        entries = sorted(
            self._entries(facts, tags, units=("shares",)),
            key=lambda item: (item.get("end", ""), item.get("filed", "")),
            reverse=True,
        )
        return float(entries[0]["val"]) if entries else None

    def _entries(self, facts: dict, tags: list[str], units: tuple[str, ...]) -> list[dict]:
        for tag in tags:
            fact = facts.get(tag)
            if not fact:
                continue
            for unit in units:
                values = fact.get("units", {}).get(unit)
                if values:
                    return [item for item in values if item.get("val") is not None]
        return []

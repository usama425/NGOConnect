"""Grant and fund arithmetic with no Frappe imports: budget variance, spending pace, indirect costs,
reporting calendars and fund balances."""

from datetime import date, timedelta

from ngo_connect.utils.schedules import FREQUENCY_MONTHS, add_months

DIRECT = ("Personnel", "Travel", "Equipment", "Supplies", "Contractual", "Other Direct")


def line_status(budget: float, spent: float, allowed_pct: float = 10.0) -> dict:
	"""Variance of one budget line. Funders usually allow spending a little over a line without asking."""
	variance = round(spent - budget, 2)
	pct = (100.0 * variance / budget) if budget else (100.0 if spent else 0.0)
	if spent <= budget + 0.005:
		status = "Within Budget"
	elif pct <= allowed_pct + 1e-9:
		status = "Over Budget (Allowed)"
	else:
		status = "Over Allowed Variance"
	return {"variance": variance, "variance_pct": round(pct, 2), "status": status}


def can_charge(budget: float, spent: float, amount: float, allowed_pct: float = 10.0) -> bool:
	return spent + amount <= budget * (1 + allowed_pct / 100.0) + 0.005


def elapsed_pct(start: date, end: date, today: date) -> float:
	if not start or not end or end <= start:
		return 100.0
	if today <= start:
		return 0.0
	if today >= end:
		return 100.0
	return round(100.0 * (today - start).days / (end - start).days, 1)


def pace(spent: float, budget: float, start: date, end: date, today: date, tolerance: float = 15.0) -> dict:
	"""Compare the share of the budget spent with the share of the grant period gone."""
	time_pct = elapsed_pct(start, end, today)
	spend_pct = round(100.0 * spent / budget, 1) if budget else 0.0
	if spend_pct > time_pct + tolerance:
		status = "Overspending"
	elif spend_pct < time_pct - tolerance:
		status = "Underspending"
	else:
		status = "On Track"
	return {"time_pct": time_pct, "spend_pct": spend_pct, "status": status}


def indirect_check(lines: list[dict], rate_pct: float) -> tuple[float, float, bool]:
	"""(indirect budget, allowed indirect, within the rate) where the allowed indirect is the rate on the
	direct lines."""
	direct = sum(line["amount"] for line in lines if line["category"] in DIRECT)
	indirect = sum(line["amount"] for line in lines if line["category"] == "Indirect")
	allowed = round(direct * (rate_pct or 0) / 100.0, 2)
	return round(indirect, 2), allowed, indirect <= allowed + 0.005 or not rate_pct


def report_schedule(
	start: date, end: date, frequency: str, due_days: int = 30, final_days: int = 60
) -> list[dict]:
	"""Reporting periods of a grant: one interim report per period (due `due_days` after it ends) and a
	final report for the whole grant (due `final_days` after the end)."""
	out = []
	if frequency in FREQUENCY_MONTHS:
		step = FREQUENCY_MONTHS[frequency]
		period_start = start
		while True:
			period_end = add_months(period_start, step) - timedelta(days=1)
			if period_end >= end:
				break
			out.append(
				{
					"report_type": "Interim",
					"period_from": period_start,
					"period_to": period_end,
					"due_date": period_end + timedelta(days=due_days),
				}
			)
			period_start = period_end + timedelta(days=1)
	out.append(
		{
			"report_type": "Final",
			"period_from": start,
			"period_to": end,
			"due_date": end + timedelta(days=final_days),
		}
	)
	return out


def fund_balance(
	opening: float, income: float, expense: float, released_out: float = 0.0, released_in: float = 0.0
) -> float:
	return round(opening + income - expense - released_out + released_in, 2)


def tranche_status(received: bool, due: date, today: date, requested: bool = False) -> str:
	if received:
		return "Received"
	if requested:
		return "Requested"
	return "Overdue" if due < today else "Expected"

"""Dates and money with no Frappe imports: pledge instalments, payment allocation, recurring gift dates,
fiscal years, tax-deductible amounts and matching gifts."""

import calendar
from datetime import date

FREQUENCY_MONTHS = {"Monthly": 1, "Quarterly": 3, "Half-Yearly": 6, "Yearly": 12}


def add_months(day: date, months: int, anchor_day: int | None = None) -> date:
	"""Move by whole months keeping the anchor day (31 January + 1 month = 28/29 February, then 31 March)."""
	month_index = day.month - 1 + months
	year = day.year + month_index // 12
	month = month_index % 12 + 1
	wanted = anchor_day or day.day
	return date(year, month, min(wanted, calendar.monthrange(year, month)[1]))


def split_amount(total: float, parts: int, precision: int = 2) -> list[float]:
	"""Equal parts that add up exactly to the total; the rounding difference goes on the last part."""
	if parts < 1:
		raise ValueError("At least one instalment")
	each = round(total / parts, precision)
	amounts = [each] * parts
	amounts[-1] = round(total - each * (parts - 1), precision)
	return amounts


def pledge_schedule(total: float, instalments: int, frequency: str, start: date) -> list[tuple[date, float]]:
	if frequency == "One-off" or instalments <= 1:
		return [(start, round(total, 2))]
	step = FREQUENCY_MONTHS[frequency]
	amounts = split_amount(total, instalments)
	return [(add_months(start, i * step, start.day), amounts[i]) for i in range(instalments)]


def allocate(instalments: list[dict], payment: float) -> tuple[list[dict], float]:
	"""Apply a payment to instalments oldest first: [{"due_date", "amount", "paid"}] → (updated, left over)."""
	left = round(payment, 2)
	out = []
	for instalment in sorted(instalments, key=lambda r: r["due_date"]):
		row = dict(instalment)
		open_amount = round(row["amount"] - row.get("paid", 0), 2)
		take = min(open_amount, left) if open_amount > 0 else 0
		row["paid"] = round(row.get("paid", 0) + take, 2)
		left = round(left - take, 2)
		out.append(row)
	return out, left


def instalment_status(amount: float, paid: float, due: date, today: date) -> str:
	if paid >= amount - 0.005:
		return "Paid"
	if due < today:
		return "Overdue" if not paid else "Partly Paid"
	return "Partly Paid" if paid else "Due"


def next_recurring(frequency: str, start: date, after: date, day_of_month: int | None = None) -> date:
	"""The first scheduled date on or after `after` for a gift that started on `start`."""
	step = FREQUENCY_MONTHS[frequency]
	anchor = day_of_month or start.day
	first = date(start.year, start.month, min(anchor, calendar.monthrange(start.year, start.month)[1]))
	if first < start:
		first = add_months(first, step, anchor)
	n = 0
	current = first
	while current < after:
		n += 1
		current = add_months(first, n * step, anchor)
	return current


def fiscal_year(day: date, start_month: int = 1) -> tuple[date, date, str]:
	"""(first day, last day, label) of the fiscal year holding the day. A January start gives '2026';
	an April start gives '2026-27'."""
	start_month = start_month or 1
	year = day.year if day.month >= start_month else day.year - 1
	first = date(year, start_month, 1)
	last = add_months(first, 12)
	last = date.fromordinal(last.toordinal() - 1)
	label = str(year) if start_month == 1 else f"{year}-{str(year + 1)[-2:]}"
	return first, last, label


def deductible(amount: float, benefit_value: float = 0.0) -> float:
	"""The part of a gift that counts for a tax receipt: the gift less the value of anything received."""
	return round(max(0.0, amount - (benefit_value or 0.0)), 2)


def matching_amount(
	amount: float, ratio: float, used_this_year: float = 0.0, annual_cap: float = 0.0
) -> float:
	"""What an employer matches: amount x ratio, within what is left of its yearly cap per employee
	(0 = no cap)."""
	match = amount * (ratio or 0)
	if annual_cap:
		match = min(match, max(0.0, annual_cap - used_this_year))
	return round(max(0.0, match), 2)

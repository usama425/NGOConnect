"""Fund balances and campaign results, rebuilt from the documents that move money."""

import frappe
from frappe.utils import flt

from ngo_connect.utils.grants import fund_balance
from ngo_connect.utils.settings import setting


def donation_fund(donation) -> str | None:
	"""Where the unallocated part of a gift goes: its fund, else its campaign's fund, else the default."""
	if donation.get("fund"):
		return donation.fund
	if donation.get("campaign"):
		fund = frappe.db.get_value("NGO Campaign", donation.campaign, "fund")
		if fund:
			return fund
	return setting("default_fund")


def fund_income(fund: str) -> float:
	"""Received gifts credited to the fund (the unallocated part of gifts to it plus allocation rows) and
	grant tranches received for grants that use it."""
	direct = frappe.db.sql(
		"""select sum(d.amount - ifnull((select sum(a.amount) from `tabNGO Donation Allocation` a
			where a.parent = d.name and a.parenttype = 'NGO Donation'), 0))
		from `tabNGO Donation` d where d.docstatus = 1 and d.status = 'Received' and d.fund = %s""",
		fund,
	)[0][0]
	allocated = frappe.db.sql(
		"""select sum(a.amount) from `tabNGO Donation Allocation` a join `tabNGO Donation` d on d.name = a.parent
		where a.parenttype = 'NGO Donation' and d.docstatus = 1 and d.status = 'Received' and a.fund = %s""",
		fund,
	)[0][0]
	tranches = frappe.db.sql(
		"""select sum(t.received_amount) from `tabNGO Grant Tranche` t join `tabNGO Grant` g on g.name = t.parent
		where t.parenttype = 'NGO Grant' and t.status = 'Received' and g.fund = %s""",
		fund,
	)[0][0]
	return flt(direct) + flt(allocated) + flt(tranches)


def fund_expense(fund: str) -> float:
	return flt(
		frappe.db.sql(
			"""select sum(e.amount) from `tabNGO Grant Expense` e join `tabNGO Grant` g on g.name = e.grant
			where e.docstatus = 1 and g.fund = %s""",
			fund,
		)[0][0]
	)


def releases(fund: str) -> tuple[float, float]:
	out = frappe.db.sql(
		"select sum(amount) from `tabNGO Fund Release` where docstatus = 1 and from_fund = %s", fund
	)[0][0]
	into = frappe.db.sql(
		"select sum(amount) from `tabNGO Fund Release` where docstatus = 1 and to_fund = %s", fund
	)[0][0]
	return flt(out), flt(into)


def refresh_fund(name: str | None) -> None:
	if not name or not frappe.db.exists("NGO Fund", name):
		return
	opening = flt(frappe.db.get_value("NGO Fund", name, "opening_balance"))
	income, expense = fund_income(name), fund_expense(name)
	out, into = releases(name)
	frappe.db.set_value(
		"NGO Fund",
		name,
		{
			"income_total": income,
			"expense_total": expense,
			"released_out": out,
			"released_in": into,
			"balance": fund_balance(opening, income, expense, out, into),
		},
		update_modified=False,
	)


def funds_of_donation(donation) -> set:
	funds = {donation_fund(donation)}
	funds |= {row.fund for row in donation.get("allocations") or []}
	return {f for f in funds if f}


def refresh_campaign(name: str | None) -> None:
	if not name or not frappe.db.exists("NGO Campaign", name):
		return
	row = frappe.db.sql(
		"""select sum(amount) as raised, count(*) as gifts, count(distinct donor) as donors
		from `tabNGO Donation` where docstatus = 1 and status = 'Received' and campaign = %s""",
		name,
		as_dict=True,
	)[0]
	goal, cost = frappe.db.get_value("NGO Campaign", name, ["goal", "cost"])
	raised = flt(row.raised)
	frappe.db.set_value(
		"NGO Campaign",
		name,
		{
			"raised": raised,
			"gift_count": row.gifts or 0,
			"donor_count": row.donors or 0,
			"progress": round(100 * raised / flt(goal), 1) if flt(goal) else 0,
			"roi": round(raised / flt(cost), 2) if flt(cost) else 0,
			"cost_per_dollar": round(flt(cost) / raised, 2) if raised else 0,
		},
		update_modified=False,
	)

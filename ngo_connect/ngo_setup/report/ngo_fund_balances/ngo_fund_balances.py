# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt

from ngo_connect.utils.funds import refresh_fund
from ngo_connect.utils.reports import col


def execute(filters=None):
	filters = frappe._dict(filters or {})
	query = {} if filters.get("include_inactive") else {"is_active": 1}
	if filters.get("fund_type"):
		query["fund_type"] = filters.fund_type
	names = frappe.get_all("NGO Fund", filters=query, pluck="name")
	for name in names:
		refresh_fund(name)
	rows = frappe.get_all(
		"NGO Fund",
		filters={"name": ["in", names or [""]]},
		fields=[
			"name",
			"fund_type",
			"program",
			"opening_balance",
			"income_total",
			"expense_total",
			"released_out",
			"released_in",
			"balance",
			"currency",
		],
		order_by="fund_type, name",
	)
	columns = [
		col("Fund", "name", "Link", 200, "NGO Fund"),
		col("Type", "fund_type", "Data", 110),
		col("Program", "program", "Link", 140, "NGO Program"),
		col("Opening", "opening_balance", "Currency", 110, "currency"),
		col("Income", "income_total", "Currency", 120, "currency"),
		col("Spent", "expense_total", "Currency", 120, "currency"),
		col("Released Out", "released_out", "Currency", 110, "currency"),
		col("Released In", "released_in", "Currency", 110, "currency"),
		col("Balance", "balance", "Currency", 130, "currency"),
		{"fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1},
	]
	by_type: dict = {}
	for r in rows:
		by_type[r.fund_type] = by_type.get(r.fund_type, 0) + flt(r.balance)
	summary = [
		{
			"label": _(t),
			"value": v,
			"datatype": "Currency",
			"indicator": "green" if t == "Unrestricted" else "blue",
		}
		for t, v in by_type.items()
	]
	return columns, rows, None, None, summary

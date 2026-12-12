# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt

from ngo_connect.utils.grant_ops import budget_vs_actual
from ngo_connect.utils.reports import col


def execute(filters=None):
	filters = frappe._dict(filters or {})
	grants = (
		[filters.grant]
		if filters.get("grant")
		else frappe.get_all(
			"NGO Grant", filters={"status": ["in", ["Awarded", "Active"]]}, pluck="name", order_by="name"
		)
	)
	rows = []
	for grant in grants:
		title, currency = frappe.db.get_value("NGO Grant", grant, ["title", "currency"])
		lines = budget_vs_actual(grant, filters.get("to_date"))
		for line in lines:
			rows.append(dict(line, grant=grant, title=title, currency=currency, indent=1))
		rows.append(
			{
				"grant": grant,
				"title": title,
				"category": _("Total"),
				"budget": sum(flt(x["budget"]) for x in lines),
				"spent": sum(flt(x["spent"]) for x in lines),
				"remaining": sum(flt(x["remaining"]) for x in lines),
				"currency": currency,
				"bold": 1,
			}
		)
	columns = [
		col("Grant", "grant", "Link", 140, "NGO Grant"),
		col("Title", "title", "Data", 180),
		col("Budget Line", "category", "Data", 120),
		col("Description", "description", "Data", 160),
		col("Budget", "budget", "Currency", 110, "currency"),
		col("Spent", "spent", "Currency", 110, "currency"),
		col("Remaining", "remaining", "Currency", 110, "currency"),
		col("Variance %", "variance_pct", "Percent", 95),
		col("Status", "status", "Data", 170),
		{"fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1},
	]
	chart = None
	if filters.get("grant") and rows:
		lines = [r for r in rows if not r.get("bold")]
		chart = {
			"data": {
				"labels": [r["category"] for r in lines],
				"datasets": [
					{"name": _("Budget"), "values": [flt(r["budget"]) for r in lines]},
					{"name": _("Spent"), "values": [flt(r["spent"]) for r in lines]},
				],
			},
			"type": "bar",
			"colors": ["#d1d5db", "#be185d"],
		}
	return columns, rows, None, chart

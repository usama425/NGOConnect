# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt

from ngo_connect.utils.donors import GIFT_RANGES, gift_range
from ngo_connect.utils.reports import col, date_range


def execute(filters=None):
	"""The gift pyramid: how many gifts and donors fall in each size band, and what share of the money."""
	filters = frappe._dict(filters or {})
	start, end = date_range(filters)
	query = {"docstatus": 1, "status": "Received", "donation_date": [">=", start]}
	query["donation_date"] = ["between", [start, frappe.utils.add_days(end, -1)]]
	for k in ("campaign", "fund"):
		if filters.get(k):
			query[k] = filters[k]
	gifts = frappe.get_all("NGO Donation", filters=query, fields=["donor", "amount"])
	total = sum(flt(g.amount) for g in gifts) or 1
	bands = {label: {"gifts": 0, "amount": 0.0, "donors": set()} for _u, label in GIFT_RANGES}
	for g in gifts:
		b = bands[gift_range(flt(g.amount))]
		b["gifts"] += 1
		b["amount"] += flt(g.amount)
		b["donors"].add(g.donor)
	rows = []
	running = 0.0
	for _u, label in reversed(GIFT_RANGES):
		b = bands[label]
		running += b["amount"]
		rows.append(
			{
				"band": label,
				"gifts": b["gifts"],
				"donors": len(b["donors"]),
				"amount": b["amount"],
				"share": 100 * b["amount"] / total,
				"cumulative": 100 * running / total,
			}
		)
	columns = [
		col("Gift Size", "band", "Data", 150),
		col("Gifts", "gifts", "Int", 80),
		col("Donors", "donors", "Int", 80),
		col("Amount", "amount", "Currency", 130),
		col("Share of Money", "share", "Percent", 120),
		col("Cumulative (largest first)", "cumulative", "Percent", 170),
	]
	chart = {
		"data": {
			"labels": [r["band"] for r in rows],
			"datasets": [{"name": _("Amount"), "values": [r["amount"] for r in rows]}],
		},
		"type": "bar",
		"colors": ["#be185d"],
	}
	return columns, rows, None, chart if gifts else None

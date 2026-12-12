# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt

from ngo_connect.utils.reports import col


def execute(filters=None):
	filters = frappe._dict(filters or {})
	query = {k: filters[k] for k in ("status", "campaign_type") if filters.get(k)}
	rows = frappe.get_all(
		"NGO Campaign",
		filters=query,
		fields=[
			"name",
			"campaign_type",
			"status",
			"start_date",
			"end_date",
			"goal",
			"raised",
			"progress",
			"donor_count",
			"gift_count",
			"cost",
			"roi",
			"cost_per_dollar",
			"currency",
		],
		order_by="raised desc",
	)
	for r in rows:
		r.average_gift = flt(r.raised) / r.gift_count if r.gift_count else 0
		r.new_donors = frappe.db.sql(
			"""select count(distinct d.donor) from `tabNGO Donation` d where d.campaign = %s and d.docstatus = 1 and d.status = 'Received'
			and not exists (select 1 from `tabNGO Donation` p where p.donor = d.donor and p.docstatus = 1 and p.status = 'Received'
				and p.donation_date < d.donation_date)""",
			r.name,
		)[0][0]
	columns = [
		col("Campaign", "name", "Link", 180, "NGO Campaign"),
		col("Type", "campaign_type", "Data", 100),
		col("Status", "status", "Data", 90),
		col("Start", "start_date", "Date", 90),
		col("End", "end_date", "Date", 90),
		col("Goal", "goal", "Currency", 110, "currency"),
		col("Raised", "raised", "Currency", 110, "currency"),
		col("Progress", "progress", "Percent", 85),
		col("Donors", "donor_count", "Int", 75),
		col("New Donors", "new_donors", "Int", 90),
		col("Gifts", "gift_count", "Int", 65),
		col("Average Gift", "average_gift", "Currency", 105, "currency"),
		col("Cost", "cost", "Currency", 100, "currency"),
		col("Return on Cost", "roi", "Float", 105),
		col("Cost to Raise One", "cost_per_dollar", "Float", 125),
		{"fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1},
	]
	chart = {
		"data": {
			"labels": [r.name for r in rows[:12]],
			"datasets": [
				{"name": _("Raised"), "values": [flt(r.raised) for r in rows[:12]]},
				{"name": _("Goal"), "values": [flt(r.goal) for r in rows[:12]]},
			],
		},
		"type": "bar",
		"colors": ["#be185d", "#d1d5db"],
	}
	return columns, rows, None, chart if rows else None

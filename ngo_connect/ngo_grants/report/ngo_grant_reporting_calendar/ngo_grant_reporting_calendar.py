# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import add_days, cint, date_diff, getdate

from ngo_connect.utils.reports import col
from ngo_connect.utils.settings import today


def execute(filters=None):
	filters = frappe._dict(filters or {})
	day = getdate(today())
	query = {"due_date": ["<=", add_days(day, cint(filters.get("days") or 90))]}
	if not filters.get("include_done"):
		query["status"] = ["in", ["Due", "In Progress", "Revision Requested"]]
	rows = frappe.get_all(
		"NGO Grant Report",
		filters=query,
		fields=[
			"name",
			"grant",
			"grant_title",
			"report_type",
			"period_from",
			"period_to",
			"due_date",
			"status",
			"submitted_on",
		],
		order_by="due_date asc",
	)
	for r in rows:
		r.funder, r.officer = frappe.db.get_value("NGO Grant", r.grant, ["funder", "grants_officer"])
		r.days_left = date_diff(r.due_date, day)
		r.late = 1 if r.status in ("Due", "In Progress", "Revision Requested") and r.days_left < 0 else 0
	columns = [
		col("Report", "name", "Link", 140, "NGO Grant Report"),
		col("Grant", "grant", "Link", 130, "NGO Grant"),
		col("Title", "grant_title", "Data", 180),
		col("Funder", "funder", "Link", 140, "NGO Funder"),
		col("Type", "report_type", "Data", 80),
		col("Period From", "period_from", "Date", 95),
		col("Period To", "period_to", "Date", 95),
		col("Due", "due_date", "Date", 95),
		col("Days Left", "days_left", "Int", 80),
		col("Late", "late", "Check", 55),
		col("Status", "status", "Data", 130),
		col("Grants Officer", "officer", "Link", 140, "User"),
	]
	summary = [
		{"label": _("Late"), "value": sum(r.late for r in rows), "indicator": "red"},
		{
			"label": _("Due in 30 days"),
			"value": sum(1 for r in rows if not r.late and r.days_left <= 30 and r.status != "Accepted"),
			"indicator": "orange",
		},
	]
	return columns, rows, None, None, summary

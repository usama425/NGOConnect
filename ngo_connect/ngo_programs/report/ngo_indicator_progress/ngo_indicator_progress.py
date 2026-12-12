# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _

from ngo_connect.utils.reports import col


def execute(filters=None):
	filters = frappe._dict(filters or {})
	query = {}
	if filters.get("project"):
		query["project"] = filters.project
	elif filters.get("program"):
		query["project"] = [
			"in",
			frappe.get_all("NGO Project", filters={"program": filters.program}, pluck="name") or [""],
		]
	if filters.get("rag_status"):
		query["rag_status"] = filters.rag_status
	rows = frappe.get_all(
		"NGO Indicator",
		filters=query,
		fields=[
			"name",
			"indicator_name",
			"project",
			"level",
			"unit",
			"baseline",
			"target",
			"direction",
			"latest_value",
			"progress",
			"rag_status",
			"source",
			"frequency",
		],
		order_by="project, level, indicator_name",
	)
	for r in rows:
		r.program = frappe.db.get_value("NGO Project", r.project, "program")
		r.last_period = frappe.db.sql(
			"select max(period_end) from `tabNGO Indicator Result` where parent = %s and parenttype = 'NGO Indicator'",
			r.name,
		)[0][0]
	columns = [
		col("Indicator", "name", "Link", 110, "NGO Indicator"),
		col("Name", "indicator_name", "Data", 220),
		col("Program", "program", "Link", 130, "NGO Program"),
		col("Project", "project", "Link", 140, "NGO Project"),
		col("Level", "level", "Data", 75),
		col("Unit", "unit", "Data", 80),
		col("Baseline", "baseline", "Float", 85),
		col("Target", "target", "Float", 85),
		col("Latest", "latest_value", "Float", 85),
		col("Last Period", "last_period", "Date", 95),
		col("Progress", "progress", "Percent", 90),
		col("RAG", "rag_status", "Data", 70),
		col("Source", "source", "Data", 140),
	]
	summary = [
		{
			"label": _(c),
			"value": sum(1 for r in rows if r.rag_status == c),
			"indicator": {"Green": "green", "Amber": "orange", "Red": "red"}[c],
		}
		for c in ("Green", "Amber", "Red")
	]
	return columns, rows, None, None, summary

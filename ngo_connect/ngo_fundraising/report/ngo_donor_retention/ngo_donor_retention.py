# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import cint, getdate

from ngo_connect.utils.donors import retention
from ngo_connect.utils.reports import col
from ngo_connect.utils.settings import today


def execute(filters=None):
	filters = frappe._dict(filters or {})
	years_back = max(1, min(cint(filters.get("years") or 5), 20))
	this_year = getdate(today()).year
	years: dict = {}
	for donor, year in frappe.db.sql(
		"""select donor, year(donation_date) from `tabNGO Donation`
		where docstatus = 1 and status = 'Received' group by donor, year(donation_date)"""
	):
		years.setdefault(donor, set()).add(int(year))
	rows = []
	for year in range(this_year - years_back + 1, this_year + 1):
		r = retention(years, year)
		r["year"] = str(year)
		rows.append(r)
	columns = [
		col("Year", "year", "Data", 80),
		col("Donors Last Year", "last_year", "Int", 120),
		col("Donors", "this_year", "Int", 80),
		col("Retained", "retained", "Int", 85),
		col("New", "new", "Int", 70),
		col("Reactivated", "reactivated", "Int", 100),
		col("Lapsed", "lapsed", "Int", 75),
		col("Retention %", "retention_rate", "Percent", 100),
	]
	chart = {
		"data": {
			"labels": [r["year"] for r in rows],
			"datasets": [
				{"name": _("Retained"), "values": [r["retained"] for r in rows]},
				{"name": _("New"), "values": [r["new"] for r in rows]},
				{"name": _("Reactivated"), "values": [r["reactivated"] for r in rows]},
			],
		},
		"type": "bar",
		"barOptions": {"stacked": 1},
		"colors": ["#16a34a", "#2563eb", "#9333ea"],
	}
	return (
		columns,
		rows,
		_("Calendar years. Retention is the share of last year's donors who gave again."),
		chart,
	)

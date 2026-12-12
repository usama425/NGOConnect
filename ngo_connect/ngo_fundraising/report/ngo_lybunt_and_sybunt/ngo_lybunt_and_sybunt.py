# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt, getdate

from ngo_connect.utils.donors import giving_status
from ngo_connect.utils.reports import col
from ngo_connect.utils.settings import today


def execute(filters=None):
	filters = frappe._dict(filters or {})
	year = getdate(today()).year
	show = filters.get("show") or "LYBUNT and SYBUNT"
	wanted = {"LYBUNT", "SYBUNT"} if show == "LYBUNT and SYBUNT" else {show}
	data: dict = {}
	for donor, y, amount in frappe.db.sql(
		"""select donor, year(donation_date), sum(amount) from `tabNGO Donation`
		where docstatus = 1 and status = 'Received' group by donor, year(donation_date)"""
	):
		data.setdefault(donor, {})[int(y)] = flt(amount)
	info = {
		d.name: d
		for d in frappe.get_all(
			"NGO Donor",
			fields=[
				"name",
				"donor_name",
				"email",
				"phone",
				"last_gift_date",
				"total_given",
				"segment",
				"owner_user",
				"do_not_contact",
				"currency",
			],
		)
	}
	rows = []
	for donor, by_year in data.items():
		status = giving_status(set(by_year), year)
		d = info.get(donor)
		if status not in wanted or not d or d.do_not_contact:
			continue
		if filters.get("min_given") and flt(d.total_given) < flt(filters.min_given):
			continue
		rows.append(
			{
				"donor": donor,
				"donor_name": d.donor_name,
				"status": status,
				"last_gift_date": d.last_gift_date,
				"last_year": by_year.get(year - 1, 0),
				"best_year": max(by_year, key=by_year.get),
				"best_year_amount": max(by_year.values()),
				"total_given": d.total_given,
				"segment": d.segment,
				"email": d.email,
				"phone": d.phone,
				"owner_user": d.owner_user,
				"currency": d.currency,
			}
		)
	rows.sort(key=lambda r: (-flt(r["last_year"]), -flt(r["total_given"])))
	columns = [
		col("Donor", "donor", "Link", 120, "NGO Donor"),
		col("Name", "donor_name", "Data", 180),
		col("Status", "status", "Data", 80),
		col("Last Gift", "last_gift_date", "Date", 95),
		col("Given Last Year", "last_year", "Currency", 120, "currency"),
		col("Best Year", "best_year", "Int", 80),
		col("Best Year Amount", "best_year_amount", "Currency", 125, "currency"),
		col("Lifetime", "total_given", "Currency", 110, "currency"),
		col("Segment", "segment", "Data", 110),
		col("Email", "email", "Data", 180),
		col("Phone", "phone", "Data", 110),
		col("Relationship Manager", "owner_user", "Link", 150, "User"),
		{"fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1},
	]
	summary = [
		{
			"label": _("LYBUNT"),
			"value": sum(1 for r in rows if r["status"] == "LYBUNT"),
			"indicator": "orange",
		},
		{"label": _("SYBUNT"), "value": sum(1 for r in rows if r["status"] == "SYBUNT"), "indicator": "red"},
		{
			"label": _("Given by them last year"),
			"value": sum(flt(r["last_year"]) for r in rows),
			"datatype": "Currency",
			"indicator": "blue",
		},
	]
	return (
		columns,
		rows,
		_(
			"LYBUNT: gave last year but not yet this year. SYBUNT: gave some year before, but not last year or this year."
		),
		None,
		summary,
	)

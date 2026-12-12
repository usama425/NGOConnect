# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt

from ngo_connect.utils.reports import col, date_range

GROUPS = {
	"Volunteer": ("h.volunteer", "Volunteer", "Link", "NGO Volunteer"),
	"Project": ("h.project", "Project", "Link", "NGO Project"),
	"Month": ("date_format(h.work_date, '%%Y-%%m')", "Month", "Data", None),
}


def execute(filters=None):
	filters = frappe._dict(filters or {})
	start, end = date_range(filters)
	expr, label, fieldtype, options = GROUPS[filters.get("group_by") or "Volunteer"]
	rows = frappe.db.sql(
		f"""select {expr} as grp, sum(h.hours) as hours, sum(h.value) as value, count(*) as entries,
			count(distinct h.volunteer) as volunteers, count(distinct h.shift) as shifts
		from `tabNGO Volunteer Hours` h where h.docstatus = 1 and h.work_date >= %s and h.work_date < %s
		group by grp order by {"grp" if filters.get("group_by") == "Month" else "hours desc"}""",
		(start, end),
		as_dict=True,
	)
	names = {}
	if (filters.get("group_by") or "Volunteer") == "Volunteer":
		names = dict(frappe.get_all("NGO Volunteer", fields=["name", "volunteer_name"], as_list=True))
	for r in rows:
		r.label = names.get(r.grp, "") if names else ""
		r.grp = r.grp or _("(none)")
	columns = [
		col(label, "grp", fieldtype, 160, options),
		col("Name", "label", "Data", 170),
		col("Hours", "hours", "Float", 90),
		col("Value of Time", "value", "Currency", 130),
		col("Entries", "entries", "Int", 75),
		col("Volunteers", "volunteers", "Int", 90),
		col("Shifts", "shifts", "Int", 70),
	]
	if not names:
		columns.pop(1)
	total = sum(flt(r.hours) for r in rows)
	summary = [
		{"label": _("Hours"), "value": round(total, 1), "indicator": "green"},
		{
			"label": _("Value of time"),
			"value": sum(flt(r.value) for r in rows),
			"datatype": "Currency",
			"indicator": "blue",
		},
	]
	return columns, rows, None, None, summary

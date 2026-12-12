"""Whitelisted endpoints: the donation and volunteer pages, the donor and volunteer portals, the NGO
dashboard, the shift board and the settings buttons."""

import json

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import add_days, cint, flt, getdate

from ngo_connect.utils.roles import require_manager, require_staff, require_volunteering
from ngo_connect.utils.settings import default_currency, setting, today


def as_dict(data) -> dict:
	if isinstance(data, str):
		data = json.loads(data or "{}")
	return data or {}


# ----------------------------------------------------------------------------- public pages


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=10, seconds=60 * 10)
def donate(data=None):
	from ngo_connect.utils.payments import donate as start

	return start(as_dict(data))


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=60 * 10)
def volunteer_apply(data=None):
	from ngo_connect.utils.portal import apply

	return apply(as_dict(data))


# ----------------------------------------------------------------------------- portals


@frappe.whitelist()
def my_receipt(donation: str):
	from ngo_connect.utils.portal import receipt_pdf

	receipt_pdf("NGO Donation", donation, "NGO Donation Receipt")


@frappe.whitelist()
def my_statement(name: str):
	from ngo_connect.utils.portal import receipt_pdf

	receipt_pdf("NGO Gift Statement", name, "NGO Annual Gift Statement")


def portal_volunteer() -> str:
	from ngo_connect.utils.portal import current_volunteer

	volunteer = current_volunteer()
	if not volunteer:
		frappe.throw(_("Your volunteer account is not active."), frappe.PermissionError)
	return volunteer


@frappe.whitelist(methods=["POST"])
def shift_signup(shift: str, join=1):
	from ngo_connect.utils.portal import signup

	signup(portal_volunteer(), shift, bool(cint(join)))


@frappe.whitelist(methods=["POST"])
def log_hours(data=None):
	from ngo_connect.utils.portal import log_hours as log

	log(portal_volunteer(), as_dict(data))


# ----------------------------------------------------------------------------- desk


@frappe.whitelist(methods=["POST"])
def invite_donor(donor: str):
	from ngo_connect.utils.portal import invite_donor as invite
	from ngo_connect.utils.roles import require_fundraising

	require_fundraising()
	return invite(donor)


@frappe.whitelist()
def dashboard():
	from ngo_connect.utils import donors as analytics
	from ngo_connect.utils.schedules import fiscal_year

	require_staff()
	day = getdate(today())
	start_month = cint(setting("fiscal_year_start_month") or 1)
	fy_start, fy_end, label = fiscal_year(day, start_month)
	ly_start, _ly_end, _l = fiscal_year(add_days(fy_start, -1), start_month)
	raised = frappe.db.sql(
		"""select sum(amount), count(*), count(distinct donor) from `tabNGO Donation`
		where docstatus = 1 and status = 'Received' and donation_date between %s and %s""",
		(fy_start, fy_end),
	)[0]
	raised_ly_to_date = frappe.db.sql(
		"""select sum(amount) from `tabNGO Donation`
		where docstatus = 1 and status = 'Received' and donation_date between %s and %s""",
		(ly_start, add_days(ly_start, (day - fy_start).days)),
	)[0][0]
	years: dict = {}
	for donor, year in frappe.db.sql(
		"""select donor, year(donation_date) from `tabNGO Donation` where docstatus = 1 and status = 'Received'
		and donation_date >= %s group by donor, year(donation_date)""",
		(add_days(ly_start, -366 * 3),),
	):
		years.setdefault(donor, set()).add(int(year))
	retention = analytics.retention(years, day.year)
	lybunt = sum(1 for ys in years.values() if analytics.giving_status(ys, day.year) == "LYBUNT")
	months = frappe.db.sql(
		"""select date_format(donation_date, '%%Y-%%m') as month, sum(amount) as amount from `tabNGO Donation`
		where docstatus = 1 and status = 'Received' and donation_date >= %s group by month order by month""",
		(add_days(day.replace(day=1), -330),),
		as_dict=True,
	)
	kpis = {
		"fiscal_year": label,
		"currency": default_currency(),
		"raised": flt(raised[0]),
		"gifts": raised[1] or 0,
		"donors": raised[2] or 0,
		"raised_last_year_to_date": flt(raised_ly_to_date),
		"retention_rate": retention["retention_rate"],
		"new_donors": retention["new"],
		"lybunt": lybunt,
		"open_pledges": flt(
			frappe.db.sql("select sum(outstanding_amount) from `tabNGO Pledge` where status = 'Open'")[0][0]
		),
		"recurring_monthly": flt(
			frappe.db.sql(
				"""select sum(case frequency when 'Monthly' then amount when 'Quarterly' then amount / 3
				when 'Half-Yearly' then amount / 6 else amount / 12 end) from `tabNGO Recurring Donation` where status = 'Active'"""
			)[0][0]
		),
		"pending_gifts": frappe.db.count("NGO Donation", {"docstatus": 0}),
		"active_grants": frappe.db.count("NGO Grant", {"status": ["in", ["Awarded", "Active"]]}),
		"reports_due": frappe.db.count(
			"NGO Grant Report",
			{
				"status": ["in", ["Due", "In Progress", "Revision Requested"]],
				"due_date": ["<=", add_days(day, 30)],
			},
		),
		"beneficiaries": frappe.db.count("NGO Beneficiary", {"status": "Active"}),
		"volunteers": frappe.db.count("NGO Volunteer", {"status": "Active"}),
		"applicants": frappe.db.count("NGO Volunteer", {"status": "Applicant"}),
		"volunteer_hours": flt(
			frappe.db.sql(
				"select sum(hours) from `tabNGO Volunteer Hours` where docstatus = 1 and work_date between %s and %s",
				(fy_start, fy_end),
			)[0][0]
		),
		"open_shifts": frappe.db.count("NGO Shift", {"status": "Open", "shift_date": [">=", day]}),
	}
	lists = {
		"campaigns": frappe.get_all(
			"NGO Campaign",
			filters={"status": "Active"},
			fields=["name", "goal", "raised", "progress", "donor_count"],
			order_by="raised desc",
			limit=6,
		),
		"funds": frappe.get_all(
			"NGO Fund",
			filters={"is_active": 1},
			fields=["name", "fund_type", "balance"],
			order_by="balance desc",
			limit=8,
		),
		"grants": frappe.get_all(
			"NGO Grant",
			filters={"status": ["in", ["Awarded", "Active"]]},
			fields=[
				"name",
				"title",
				"funder",
				"spend_rate",
				"time_elapsed",
				"spending_status",
				"next_report_due",
			],
			order_by="next_report_due asc",
			limit=6,
		),
		"top_donors": frappe.get_all(
			"NGO Donor",
			filters={"given_this_year": [">", 0]},
			fields=["name", "donor_name", "given_this_year", "segment"],
			order_by="given_this_year desc",
			limit=8,
		),
		"segments": frappe.db.sql(
			"select segment, count(*) as count from `tabNGO Donor` where ifnull(segment, '') != '' group by segment order by count desc",
			as_dict=True,
		),
		"indicators": frappe.get_all(
			"NGO Indicator",
			filters={"rag_status": ["in", ["Red", "Amber"]]},
			fields=["name", "indicator_name", "project", "progress", "rag_status"],
			order_by="progress asc",
			limit=6,
		),
	}
	return {"kpis": kpis, "months": months, "lists": lists}


@frappe.whitelist()
def shift_board(start: str | None = None):
	from ngo_connect.utils.volunteers import as_time

	require_staff()
	first = getdate(start or today())
	first = add_days(first, -first.weekday())
	shifts = frappe.get_all(
		"NGO Shift",
		filters={"shift_date": ["between", [first, add_days(first, 6)]], "status": ["!=", "Cancelled"]},
		fields=[
			"name",
			"title",
			"shift_date",
			"start_time",
			"end_time",
			"volunteers_needed",
			"filled",
			"status",
			"location",
			"project",
		],
		order_by="shift_date, start_time",
	)
	people = {}
	for row in frappe.get_all(
		"NGO Shift Signup",
		filters={
			"parenttype": "NGO Shift",
			"parent": ["in", [s.name for s in shifts] or [""]],
			"status": ["!=", "Cancelled"],
		},
		fields=["parent", "volunteer", "volunteer_name", "status"],
	):
		people.setdefault(row.parent, []).append(row)
	for s in shifts:
		s.start = as_time(s.start_time).strftime("%H:%M")
		s.end = as_time(s.end_time).strftime("%H:%M")
		s.people = people.get(s.name, [])
		s.shift_date = str(s.shift_date)
	return {"start": str(first), "shifts": shifts}


@frappe.whitelist(methods=["POST"])
def set_attendance(shift: str, volunteer: str, status: str):
	require_volunteering()
	if status not in ("Signed Up", "Confirmed", "Attended", "No Show", "Cancelled"):
		frappe.throw(_("Unknown status."))
	doc = frappe.get_doc("NGO Shift", shift)
	for row in doc.signups:
		if row.volunteer == volunteer:
			row.status = status
	doc.save()


@frappe.whitelist(methods=["POST"])
def build_statements(fiscal_year_date: str, send=0):
	from ngo_connect.utils.fundraising import build_statements as build
	from ngo_connect.utils.roles import require_fundraising

	require_fundraising()
	r = build(fiscal_year_date, bool(cint(send)))
	return _("{0}: {1} statement(s) ready, {2} emailed.").format(r["fiscal_year"], r["built"], r["sent"])


@frappe.whitelist(methods=["POST"])
def run_daily():
	from ngo_connect.tasks import daily

	require_manager()
	daily()


@frappe.whitelist(methods=["POST"])
def load_demo():
	from ngo_connect.utils.demo import load

	require_manager()
	return load()

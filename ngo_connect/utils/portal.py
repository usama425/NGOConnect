"""Donor and volunteer portals: who the logged-in person is, their gifts and receipts, shifts and hours,
and the volunteer application form."""

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate, validate_email_address

from ngo_connect.utils import volunteer_ops
from ngo_connect.utils import volunteers as calc
from ngo_connect.utils.roles import DONOR
from ngo_connect.utils.settings import setting_int, today


def current_donor() -> str | None:
	user = frappe.session.user
	if user == "Guest":
		return None
	return frappe.db.get_value("NGO Donor", {"user": user}) or frappe.db.get_value(
		"NGO Donor", {"email": (frappe.db.get_value("User", user, "email") or "").lower()}
	)


def current_volunteer() -> str | None:
	user = frappe.session.user
	if user == "Guest":
		return None
	return frappe.db.get_value("NGO Volunteer", {"user": user, "status": "Active"})


def invite_donor(donor_name: str) -> str:
	donor = frappe.get_doc("NGO Donor", donor_name)
	if not donor.email:
		frappe.throw(_("The donor has no email address."))
	if not frappe.db.exists("User", donor.email):
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": donor.email,
				"first_name": donor.donor_name,
				"user_type": "Website User",
				"send_welcome_email": 1,
			}
		)
		user.flags.ignore_permissions = True
		user.insert()
	user = frappe.get_doc("User", donor.email)
	user.add_roles(DONOR)
	donor.db_set("user", user.name)
	return user.name


def giving(donor: str) -> dict:
	gifts = frappe.get_all(
		"NGO Donation",
		filters={"donor": donor, "docstatus": 1, "status": "Received"},
		fields=["name", "donation_date", "amount", "currency", "campaign", "fund", "receipt_number"],
		order_by="donation_date desc",
	)
	years: dict = {}
	for g in gifts:
		years[g.donation_date.year] = years.get(g.donation_date.year, 0) + flt(g.amount)
	statements = frappe.get_all(
		"NGO Gift Statement",
		filters={"donor": donor, "status": ["in", ["Issued", "Sent"]]},
		fields=["name", "fiscal_year", "total_amount", "currency"],
		order_by="from_date desc",
	)
	recurring = frappe.get_all(
		"NGO Recurring Donation",
		filters={"donor": donor, "status": ["in", ["Active", "Paused"]]},
		fields=["name", "amount", "currency", "frequency", "next_date", "status"],
	)
	return {
		"gifts": gifts,
		"years": sorted(years.items(), reverse=True),
		"statements": statements,
		"recurring": recurring,
	}


def receipt_pdf(doctype: str, name: str, print_format: str):
	"""A receipt or statement PDF for the donor it belongs to (portal users have no desk read access)."""
	donor = current_donor()
	if not donor or frappe.db.get_value(doctype, name, "donor") != donor:
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	if doctype == "NGO Donation" and not frappe.db.get_value(doctype, name, "receipt_number"):
		frappe.throw(_("This gift has no receipt."))
	frappe.local.flags.ignore_print_permissions = True
	try:
		pdf = frappe.get_print(doctype, name, print_format, as_pdf=True)
	finally:
		frappe.local.flags.ignore_print_permissions = False
	frappe.local.response.filename = f"{name}.pdf"
	frappe.local.response.filecontent = pdf
	frappe.local.response.type = "download"


# ----------------------------------------------------------------------------- volunteers


def apply(data: dict) -> dict:
	if not setting_int("volunteer_page_enabled", 1):
		return {"ok": False, "message": _("We are not taking volunteer applications right now.")}
	name = (data.get("name") or "").strip()
	email = (data.get("email") or "").strip().lower()
	if not name or not email or not validate_email_address(email):
		return {"ok": False, "message": _("Please enter your name and a valid email address.")}
	if frappe.db.exists("NGO Volunteer", {"email": email}):
		return {"ok": True, "message": _("We already have your application. Thank you!")}
	skills = [s for s in (data.get("skills") or []) if frappe.db.exists("NGO Volunteer Skill", s)]
	doc = frappe.get_doc(
		{
			"doctype": "NGO Volunteer",
			"volunteer_name": name[:140],
			"email": email,
			"phone": (data.get("phone") or "").strip()[:40] or None,
			"status": "Applicant",
			"motivation": (data.get("motivation") or "").strip()[:2000] or None,
			"time_preference": data.get("time_preference")
			if data.get("time_preference") in ("Any", "Mornings", "Afternoons", "Evenings")
			else "Any",
			"skills": [{"skill": s} for s in skills],
			**{f"avail_{d}": 1 for d in calc.WEEKDAYS if d in (data.get("days") or [])},
		}
	)
	doc.insert(ignore_permissions=True)
	from ngo_connect.utils.notify import COORDINATOR_ROLE, alert, managers

	alert(
		managers(COORDINATOR_ROLE),
		_("New volunteer application from {0}").format(name),
		doc.doctype,
		doc.name,
	)
	return {"ok": True, "message": _("Thank you! We will be in touch soon.")}


def volunteering(volunteer: str) -> dict:
	day = getdate(today())
	mine = frappe.db.sql(
		"""select s.name, s.title, s.shift_date, s.start_time, s.end_time, s.location, u.status
		from `tabNGO Shift` s join `tabNGO Shift Signup` u on u.parent = s.name and u.parenttype = 'NGO Shift'
		where u.volunteer = %s and s.shift_date >= %s and s.status != 'Cancelled' and u.status in ('Signed Up', 'Confirmed')
		order by s.shift_date, s.start_time""",
		(volunteer, day),
		as_dict=True,
	)
	taken = {m.name for m in mine}
	doc = frappe.get_doc("NGO Volunteer", volunteer)
	open_shifts = []
	for s in frappe.get_all(
		"NGO Shift",
		filters={"status": "Open", "publish": 1, "shift_date": [">=", day]},
		fields=[
			"name",
			"title",
			"shift_date",
			"start_time",
			"end_time",
			"location",
			"volunteers_needed",
			"filled",
			"requires_check",
		],
		order_by="shift_date, start_time",
		limit=40,
	):
		if s.name in taken:
			continue
		if s.requires_check and not calc.check_valid(
			doc.background_check,
			getdate(doc.check_expires) if doc.check_expires else None,
			getdate(s.shift_date),
		):
			continue
		open_shifts.append(s)
	hours = frappe.get_all(
		"NGO Volunteer Hours",
		filters={"volunteer": volunteer, "docstatus": ["<", 2]},
		fields=["work_date", "hours", "activity", "docstatus"],
		order_by="work_date desc",
		limit=20,
	)
	return {"volunteer": doc, "mine": mine, "open": open_shifts, "hours": hours}


def log_hours(volunteer: str, data: dict) -> None:
	hours = flt(data.get("hours"))
	if not 0 < hours <= 24:
		frappe.throw(_("Enter between 0 and 24 hours."))
	day = getdate(data.get("work_date") or today())
	if day > getdate(today()):
		frappe.throw(_("Hours cannot be in the future."))
	frappe.get_doc(
		{
			"doctype": "NGO Volunteer Hours",
			"volunteer": volunteer,
			"work_date": day,
			"hours": hours,
			"activity": (data.get("activity") or "").strip()[:140] or None,
			"source": "Portal",
		}
	).insert(ignore_permissions=True)


def signup(volunteer: str, shift: str, join: bool = True) -> None:
	if not frappe.db.get_value("NGO Shift", {"name": shift, "publish": 1}):
		frappe.throw(_("Shift not found."))
	if join:
		volunteer_ops.sign_up(shift, volunteer, via="Portal")
	else:
		volunteer_ops.withdraw(shift, volunteer)


def time_text(value) -> str:
	return calc.as_time(value).strftime("%H:%M")

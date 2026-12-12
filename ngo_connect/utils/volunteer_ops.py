"""Volunteers on the database: approval with a portal account, background checks, shifts, matching,
attendance and hours."""

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate

from ngo_connect.utils import volunteers as calc
from ngo_connect.utils.program_ops import refresh_project
from ngo_connect.utils.roles import VOLUNTEER
from ngo_connect.utils.settings import default_currency, setting_float, setting_int, today

TAKEN = ("Signed Up", "Confirmed", "Attended")


def validate_volunteer(doc) -> None:
	doc.currency = doc.currency or default_currency()
	doc.email = (doc.email or "").strip().lower()
	if doc.background_check == "Cleared":
		if not doc.check_date:
			frappe.throw(_("Enter the date of the background check."))
		doc.check_expires = calc.check_expiry(
			getdate(doc.check_date), setting_int("background_check_months", 36)
		)
	else:
		doc.check_expires = None
	if doc.status == "Active" and not doc.joined_on:
		doc.joined_on = today()


def available_days(doc) -> set:
	return {d for d in calc.WEEKDAYS if doc.get(f"avail_{d}")}


def approve(doc) -> str | None:
	"""Make the applicant an active volunteer with a website account for /my-volunteering."""
	doc.status = "Active"
	doc.joined_on = doc.joined_on or today()
	if not doc.user:
		if frappe.db.exists("User", doc.email):
			user = frappe.get_doc("User", doc.email)
		else:
			first, _sep, last = (doc.volunteer_name or doc.email).partition(" ")
			user = frappe.get_doc(
				{
					"doctype": "User",
					"email": doc.email,
					"first_name": first,
					"last_name": last,
					"user_type": "Website User",
					"send_welcome_email": 1,
				}
			)
			user.flags.ignore_permissions = True
			user.insert()
		user.add_roles(VOLUNTEER)
		doc.user = user.name
	doc.save()
	return doc.user


def refresh_volunteer(name: str | None) -> None:
	if not name or not frappe.db.exists("NGO Volunteer", name):
		return
	year_start = getdate(today()).replace(month=1, day=1)
	row = frappe.db.sql(
		"""select sum(hours), sum(case when work_date >= %s then hours else 0 end), max(work_date), sum(value)
		from `tabNGO Volunteer Hours` where volunteer = %s and docstatus = 1""",
		(year_start, name),
	)[0]
	frappe.db.set_value(
		"NGO Volunteer",
		name,
		{
			"total_hours": flt(row[0]),
			"hours_this_year": flt(row[1]),
			"last_shift_on": row[2],
			"hours_value": flt(row[3]),
		},
		update_modified=False,
	)


# ----------------------------------------------------------------------------- shifts


def busy_windows(volunteer: str, day, exclude_shift: str | None = None) -> list:
	rows = frappe.db.sql(
		"""select s.name, s.shift_date, s.start_time, s.end_time from `tabNGO Shift` s
		join `tabNGO Shift Signup` u on u.parent = s.name and u.parenttype = 'NGO Shift'
		where u.volunteer = %s and u.status in ('Signed Up', 'Confirmed', 'Attended') and s.status != 'Cancelled'
		and s.shift_date between %s and %s and s.name != %s""",
		(volunteer, frappe.utils.add_days(day, -1), frappe.utils.add_days(day, 1), exclude_shift or ""),
		as_dict=True,
	)
	return [(r.name, calc.span(getdate(r.shift_date), r.start_time, r.end_time)) for r in rows]


def validate_shift(doc) -> None:
	if cint(doc.volunteers_needed) < 1:
		frappe.throw(_("At least one volunteer is needed."))
	if calc.as_time(doc.start_time) == calc.as_time(doc.end_time):
		frappe.throw(_("The shift starts and ends at the same time."))
	day = getdate(doc.shift_date)
	window = calc.span(day, doc.start_time, doc.end_time)
	seen = set()
	for row in doc.signups:
		if row.volunteer in seen:
			frappe.throw(_("{0} is on the shift twice.").format(row.volunteer_name or row.volunteer))
		seen.add(row.volunteer)
		if row.status not in TAKEN:
			continue
		v = frappe.db.get_value(
			"NGO Volunteer",
			row.volunteer,
			["status", "background_check", "check_expires", "volunteer_name"],
			as_dict=True,
		)
		if v.status != "Active":
			frappe.throw(_("{0} is not an active volunteer.").format(v.volunteer_name))
		if doc.requires_check and not calc.check_valid(
			v.background_check, getdate(v.check_expires) if v.check_expires else None, day
		):
			frappe.throw(_("{0} needs a cleared background check for this shift.").format(v.volunteer_name))
		for other, busy in busy_windows(row.volunteer, day, doc.name):
			if calc.overlaps(window, busy):
				frappe.throw(_("{0} is already on shift {1} at that time.").format(v.volunteer_name, other))
	doc.filled = sum(1 for r in doc.signups if r.status in TAKEN)
	if doc.status not in ("Completed", "Cancelled"):
		doc.status = calc.fill_status(cint(doc.volunteers_needed), doc.filled)
	if doc.filled > cint(doc.volunteers_needed):
		frappe.msgprint(_("The shift has more volunteers than it needs."), alert=True, indicator="orange")


def complete_shift(doc) -> list[str]:
	"""Close a shift: every volunteer must be marked Attended or No Show; attended ones get their hours."""
	undecided = [
		r.volunteer_name or r.volunteer for r in doc.signups if r.status in ("Signed Up", "Confirmed")
	]
	if undecided:
		frappe.throw(
			_("Mark these volunteers as Attended or No Show first: {0}.").format(", ".join(undecided))
		)
	if getdate(doc.shift_date) > getdate(today()):
		frappe.throw(_("The shift has not happened yet."))
	made = []
	default_hours = calc.shift_hours(getdate(doc.shift_date), doc.start_time, doc.end_time)
	for row in doc.signups:
		if row.status != "Attended" or row.hours_entry:
			continue
		entry = frappe.get_doc(
			{
				"doctype": "NGO Volunteer Hours",
				"volunteer": row.volunteer,
				"work_date": doc.shift_date,
				"hours": flt(row.hours) or default_hours,
				"shift": doc.name,
				"project": doc.project,
				"activity": doc.title,
				"source": "Shift",
			}
		)
		entry.insert(ignore_permissions=True)
		if setting_int("auto_approve_shift_hours", 1):
			entry.submit()
		row.hours = entry.hours
		row.hours_entry = entry.name
		made.append(entry.name)
	doc.status = "Completed"
	doc.save()
	return made


def suggestions(shift_name: str, limit: int = 15) -> list[dict]:
	shift = frappe.get_doc("NGO Shift", shift_name)
	day = getdate(shift.shift_date)
	on_shift = {r.volunteer for r in shift.signups}
	wanted = {r.skill for r in shift.skills}
	out = []
	for v in frappe.get_all("NGO Volunteer", filters={"status": "Active"}, pluck="name"):
		if v in on_shift:
			continue
		doc = frappe.get_doc("NGO Volunteer", v)
		result = calc.match(
			{
				"skills": {r.skill for r in doc.skills},
				"days": available_days(doc),
				"time_pref": doc.time_preference,
				"check_status": doc.background_check,
				"check_expires": getdate(doc.check_expires) if doc.check_expires else None,
				"busy": [w for _n, w in busy_windows(v, day, shift.name)],
			},
			{
				"date": day,
				"start": shift.start_time,
				"end": shift.end_time,
				"skills": wanted,
				"requires_check": shift.requires_check,
			},
		)
		if result["eligible"]:
			out.append({"volunteer": v, "volunteer_name": doc.volunteer_name, **result})
	return sorted(out, key=lambda r: -r["score"])[:limit]


def sign_up(shift_name: str, volunteer: str, via: str = "Desk") -> None:
	shift = frappe.get_doc("NGO Shift", shift_name)
	if shift.status in ("Completed", "Cancelled"):
		frappe.throw(_("The shift is {0}.").format(_(shift.status)))
	existing = next((r for r in shift.signups if r.volunteer == volunteer), None)
	if existing and existing.status in TAKEN:
		return
	if via == "Portal" and shift.filled >= cint(shift.volunteers_needed):
		frappe.throw(_("Sorry, this shift is already full."))
	if existing:
		existing.status = "Signed Up"
		existing.signed_up_via = via
	else:
		shift.append("signups", {"volunteer": volunteer, "status": "Signed Up", "signed_up_via": via})
	shift.flags.ignore_permissions = True
	shift.save()


def withdraw(shift_name: str, volunteer: str) -> None:
	shift = frappe.get_doc("NGO Shift", shift_name)
	if shift.status == "Completed":
		frappe.throw(_("The shift has already happened."))
	for row in shift.signups:
		if row.volunteer == volunteer and row.status in ("Signed Up", "Confirmed"):
			row.status = "Cancelled"
	shift.flags.ignore_permissions = True
	shift.save()


# ----------------------------------------------------------------------------- hours


def validate_hours(doc) -> None:
	doc.currency = doc.currency or default_currency()
	if not 0 < flt(doc.hours) <= 24:
		frappe.throw(_("Hours must be more than 0 and at most 24."))
	if doc.shift and not doc.project:
		doc.project = frappe.db.get_value("NGO Shift", doc.shift, "project")
	doc.value = calc.hours_value(flt(doc.hours), setting_float("hour_value", 0))


def hours_changed(doc) -> None:
	refresh_volunteer(doc.volunteer)
	refresh_project(doc.project)

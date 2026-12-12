"""Emails and bell notifications sent by NGO Connect."""

import frappe
from frappe import _

from ngo_connect.utils.roles import COORDINATOR as COORDINATOR_ROLE
from ngo_connect.utils.roles import MANAGER
from ngo_connect.utils.settings import brand_name, form_url, setting, today


def managers(role: str = MANAGER) -> list[str]:
	users = frappe.get_all(
		"Has Role", filters={"role": role, "parenttype": "User"}, pluck="parent", distinct=True
	)
	return [
		u for u in users if u not in ("Administrator", "Guest") and frappe.db.get_value("User", u, "enabled")
	]


def alert(users, subject: str, doctype: str, name: str, message: str = "") -> None:
	for user in dict.fromkeys(u for u in users if u):
		frappe.get_doc(
			{
				"doctype": "Notification Log",
				"subject": subject,
				"for_user": user,
				"type": "Alert",
				"document_type": doctype,
				"document_name": name,
				"email_content": message,
			}
		).insert(ignore_permissions=True)


def already_alerted(doctype: str, name: str, subject: str) -> bool:
	return bool(
		frappe.db.exists(
			"Notification Log",
			{
				"document_type": doctype,
				"document_name": name,
				"subject": subject,
				"creation": [">=", today()],
			},
		)
	)


def send(recipients, subject: str, template: str, args: dict, reference=None, attachments=None) -> bool:
	recipients = [r for r in dict.fromkeys(recipients or []) if r]
	if not recipients:
		return False
	frappe.sendmail(
		recipients=recipients,
		subject=subject,
		template=template,
		args=dict(args, brand=brand_name()),
		reference_doctype=reference[0] if reference else None,
		reference_name=reference[1] if reference else None,
		attachments=attachments,
	)
	return True


def donor_email(donor: str) -> str | None:
	email, blocked = frappe.db.get_value("NGO Donor", donor, ["email", "do_not_contact"]) or (None, 0)
	return None if blocked else email


def thank_you(donation, force: bool = False) -> bool:
	"""The thank-you email, with the tax receipt attached when the gift has a receipt number."""
	if donation.thank_you_sent and not force:
		return False
	email = donor_email(donation.donor)
	if not email:
		return False
	attachments = []
	if donation.receipt_number:
		attachments.append(
			frappe.attach_print(
				"NGO Donation",
				donation.name,
				print_format="NGO Donation Receipt",
				file_name=donation.receipt_number,
			)
		)
	sent = send(
		[email],
		_("Thank you for your gift to {0}").format(brand_name()),
		"ngo_connect_thank_you",
		{"doc": donation, "message": setting("thank_you_message") or ""},
		reference=(donation.doctype, donation.name),
		attachments=attachments,
	)
	if sent:
		donation.db_set(
			{
				"thank_you_sent": 1,
				"receipt_sent_on": frappe.utils.now_datetime() if donation.receipt_number else None,
			}
		)
	return sent


def statement_email(statement) -> bool:
	email = donor_email(statement.donor)
	if not email:
		return False
	return send(
		[email],
		_("Your {0} giving statement from {1}").format(statement.fiscal_year, brand_name()),
		"ngo_connect_statement",
		{"doc": statement},
		reference=(statement.doctype, statement.name),
		attachments=[
			frappe.attach_print(
				"NGO Gift Statement",
				statement.name,
				print_format="NGO Annual Gift Statement",
				file_name=statement.name,
			)
		],
	)


def link(doctype: str, name: str) -> str:
	return form_url(doctype, name, full=True)


def pledge_reminders() -> int:
	count = 0
	for p in frappe.get_all(
		"NGO Pledge",
		filters={"status": "Open", "next_due_date": ["<", today()]},
		fields=["name", "donor", "donor_name", "outstanding_amount"],
	):
		owner = frappe.db.get_value("NGO Donor", p.donor, "owner_user")
		subject = _("Pledge {0} from {1} has an overdue instalment").format(p.name, p.donor_name)
		if not already_alerted("NGO Pledge", p.name, subject):
			alert([owner] if owner else managers(), subject, "NGO Pledge", p.name)
			count += 1
	return count


def report_reminders() -> int:
	from frappe.utils import add_days

	count = 0
	for r in frappe.get_all(
		"NGO Grant Report",
		filters={
			"status": ["in", ["Due", "In Progress", "Revision Requested"]],
			"due_date": ["<=", add_days(today(), 14)],
		},
		fields=["name", "grant", "grant_title", "due_date"],
	):
		officer = frappe.db.get_value("NGO Grant", r.grant, "grants_officer")
		subject = _("Report {0} for {1} is due on {2}").format(
			r.name, r.grant_title, frappe.utils.formatdate(r.due_date)
		)
		if not already_alerted("NGO Grant Report", r.name, subject):
			alert([officer] if officer else managers(), subject, "NGO Grant Report", r.name)
			count += 1
	return count


def check_reminders() -> int:
	from frappe.utils import add_days

	count = 0
	for v in frappe.get_all(
		"NGO Volunteer",
		filters={
			"status": "Active",
			"background_check": "Cleared",
			"check_expires": ["between", [today(), add_days(today(), 30)]],
		},
		fields=["name", "volunteer_name", "check_expires"],
	):
		subject = _("{0}'s background check expires on {1}").format(
			v.volunteer_name, frappe.utils.formatdate(v.check_expires)
		)
		if not already_alerted("NGO Volunteer", v.name, subject):
			alert(managers(COORDINATOR_ROLE) or managers(), subject, "NGO Volunteer", v.name)
			count += 1
	return count


def shift_reminders() -> int:
	"""Email each volunteer the day before their shift."""
	from frappe.utils import add_days

	from ngo_connect.utils.portal import time_text

	tomorrow = add_days(today(), 1)
	count = 0
	for s in frappe.get_all(
		"NGO Shift",
		filters={"shift_date": tomorrow, "status": ["in", ["Open", "Full"]]},
		fields=["name", "title", "shift_date", "start_time", "end_time", "location"],
	):
		for row in frappe.get_all(
			"NGO Shift Signup",
			filters={
				"parent": s.name,
				"parenttype": "NGO Shift",
				"status": ["in", ["Signed Up", "Confirmed"]],
			},
			fields=["volunteer", "volunteer_name"],
		):
			email = frappe.db.get_value("NGO Volunteer", row.volunteer, "email")
			if send(
				[email],
				_("Reminder: {0} tomorrow").format(s.title),
				"ngo_connect_shift_reminder",
				{
					"shift": s,
					"name": row.volunteer_name,
					"start": time_text(s.start_time),
					"end": time_text(s.end_time),
				},
				reference=("NGO Shift", s.name),
			):
				count += 1
	return count

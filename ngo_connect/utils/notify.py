"""Emails and bell notifications sent by NGO Connect."""

import frappe
from frappe import _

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

"""The public donation page: donor lookup or creation, the pending gift, and the Frappe Payments app
handshake when a payment gateway is configured."""

import json

import frappe
from frappe import _
from frappe.utils import cint, flt, validate_email_address

from ngo_connect.utils.dedupe import norm_email
from ngo_connect.utils.settings import (
	brand_name,
	default_currency,
	has_payments,
	run_as,
	setting,
	setting_int,
	today,
)


def find_or_create_donor(
	name: str, email: str, phone: str | None = None, email_optin: bool = False, wants_receipts: bool = True
) -> str:
	email = norm_email(email)
	existing = frappe.db.get_value("NGO Donor", {"email": email})
	if existing:
		if email_optin and not frappe.db.get_value("NGO Donor", existing, "email_optin"):
			frappe.db.set_value("NGO Donor", existing, {"email_optin": 1, "consent_date": today()})
		return existing
	donor = frappe.get_doc(
		{
			"doctype": "NGO Donor",
			"donor_name": name.strip()[:140],
			"donor_type": "Individual",
			"email": email,
			"phone": (phone or "").strip()[:40] or None,
			"email_optin": 1 if email_optin else 0,
			"wants_receipts": 1 if wants_receipts else 0,
		}
	)
	donor.insert(ignore_permissions=True)
	return donor.name


def donate(data: dict) -> dict:
	if not setting_int("donation_page_enabled", 1):
		return {"ok": False, "message": _("Online giving is closed at the moment.")}
	amount = flt(data.get("amount"))
	name = (data.get("name") or "").strip()
	email = (data.get("email") or "").strip()
	if amount < 1:
		return {"ok": False, "message": _("Please enter an amount.")}
	if amount > 1_000_000:
		return {"ok": False, "message": _("For gifts this large, please contact us.")}
	if not name or not email or not validate_email_address(email):
		return {"ok": False, "message": _("Please enter your name and a valid email address.")}
	campaign = data.get("campaign") or None
	if campaign and not frappe.db.get_value(
		"NGO Campaign", {"name": campaign, "show_on_donation_page": 1, "status": "Active"}
	):
		campaign = None
	donor = find_or_create_donor(
		name,
		email,
		data.get("phone"),
		bool(cint(data.get("email_optin"))),
		bool(cint(data.get("wants_receipt", 1))),
	)
	gateway = setting("payment_gateway") if has_payments() else None
	gift = frappe.get_doc(
		{
			"doctype": "NGO Donation",
			"donor": donor,
			"donation_date": today(),
			"amount": amount,
			"currency": default_currency(),
			"mode": "Online" if gateway else "Bank Transfer",
			"campaign": campaign or setting("default_campaign"),
			"anonymous": 1 if cint(data.get("anonymous")) else 0,
			"tribute_type": data.get("tribute_type")
			if data.get("tribute_type") in ("In Honour Of", "In Memory Of")
			else None,
			"tribute_name": (data.get("tribute_name") or "").strip()[:140] or None,
			"source": "Donation Page",
			"status": "Pending Payment",
		}
	)
	gift.insert(ignore_permissions=True)
	if gateway:
		from payments.utils import get_payment_gateway_controller

		controller = get_payment_gateway_controller(gateway)
		url = controller.get_payment_url(
			amount=amount,
			title=brand_name(),
			description=_("Donation {0}").format(gift.name),
			reference_doctype=gift.doctype,
			reference_docname=gift.name,
			payer_email=norm_email(email),
			payer_name=name,
			order_id=gift.name,
			currency=gift.currency,
			payment_gateway=gateway,
			redirect_to=f"/donate?thanks={gift.name}",
		)
		return {"ok": True, "redirect": url}
	return {
		"ok": True,
		"reference": gift.name,
		"instructions": setting("bank_instructions") or _("We will send you our bank details by email."),
	}


def paid_amount(gift) -> float | None:
	"""The amount the gateway confirmed, from the completed Integration Request (never from the browser)."""
	request = frappe.db.get_value(
		"Integration Request",
		{"reference_doctype": gift.doctype, "reference_docname": gift.name, "status": "Completed"},
		["name", "data"],
		as_dict=True,
	)
	if not request:
		return None
	try:
		data = json.loads(request.data or "{}")
	except ValueError:
		data = {}
	gift.flags.integration_request = request.name
	return flt(data.get("amount")) if data.get("amount") is not None else flt(gift.amount)


def payment_authorized(gift, status=None) -> None:
	if status != "Completed" or gift.docstatus != 0:
		return
	amount = paid_amount(gift)
	if amount is None or abs(amount - flt(gift.amount)) > 0.01:
		frappe.log_error(title="NGO Connect: payment does not match", message=f"{gift.name}: paid {amount}")
		return
	with run_as("Administrator"):
		doc = frappe.get_doc(gift.doctype, gift.name)
		doc.mode = "Online"
		doc.online_reference = gift.flags.integration_request
		doc.submit()

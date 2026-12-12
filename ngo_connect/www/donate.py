import frappe
from frappe import _
from frappe.utils import flt

from ngo_connect.utils.settings import brand_name, default_currency, setting, setting_int

no_cache = 1


def get_context(context):
	context.no_cache = 1
	context.brand = brand_name()
	context.title = _("Donate to {0}").format(context.brand)
	context.enabled = bool(setting_int("donation_page_enabled", 1))
	context.currency = default_currency()
	context.symbol = frappe.db.get_value("Currency", context.currency, "symbol") or context.currency
	amounts = []
	for part in (setting("suggested_amounts") or "25, 50, 100, 250").split(","):
		value = flt(part.strip()) if part.strip() else 0
		if value > 0:
			amounts.append(int(value) if value == int(value) else value)
	context.amounts = amounts
	context.campaigns = frappe.get_all(
		"NGO Campaign",
		filters={"show_on_donation_page": 1, "status": "Active"},
		fields=["name", "campaign_name", "description", "goal", "raised", "progress"],
		order_by="start_date desc",
	)
	context.preselect = frappe.form_dict.campaign or setting("default_campaign") or ""
	context.thanks = None
	if frappe.form_dict.thanks:
		status = frappe.db.get_value("NGO Donation", frappe.form_dict.thanks, "status")
		context.thanks = "received" if status == "Received" else "processing"
	return context

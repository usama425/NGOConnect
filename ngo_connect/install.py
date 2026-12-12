"""Install NGO Connect: roles, a general fund, volunteer skills and settings."""

import frappe
from frappe import _

from ngo_connect.utils.roles import ROLES
from ngo_connect.utils.settings import SETTINGS, clear_cache

SKILLS = [
	"Driving",
	"First Aid",
	"Teaching",
	"Cooking",
	"Fundraising",
	"Translation",
	"IT Support",
	"Event Support",
]


def after_install():
	create_roles()
	sync_custom_fields()
	create_masters()
	setup_settings()
	frappe.db.commit()
	print(_("NGO Connect installed. Open NGO Connect Settings to set the currency and receipts."))


def after_migrate():
	sync_custom_fields()


def sync_custom_fields():
	from ngo_connect.utils.erpnext import sync_custom_fields as sync

	sync()


def before_uninstall():
	from ngo_connect.utils.erpnext import get_custom_fields

	for doctype, fields in get_custom_fields().items():
		for field in fields:
			frappe.db.delete("Custom Field", {"dt": doctype, "fieldname": field["fieldname"]})


def before_tests():
	frappe.clear_cache()
	after_install()


def create_roles():
	for role, desk_access in ROLES:
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": desk_access}).insert(
				ignore_permissions=True
			)
	clear_cache()


def create_masters():
	if not frappe.db.exists("NGO Fund", "General Fund"):
		frappe.get_doc(
			{
				"doctype": "NGO Fund",
				"fund_name": "General Fund",
				"fund_type": "Unrestricted",
				"purpose": _("Gifts that can be used wherever they are needed most."),
			}
		).insert(ignore_permissions=True)
	for skill in SKILLS:
		if not frappe.db.exists("NGO Volunteer Skill", skill):
			frappe.get_doc({"doctype": "NGO Volunteer Skill", "skill_name": skill}).insert(
				ignore_permissions=True
			)


def setup_settings():
	from ngo_connect.utils.settings import default_currency

	settings = frappe.get_single(SETTINGS)
	if not settings.currency:
		settings.currency = default_currency()
	if not settings.default_fund and frappe.db.exists("NGO Fund", "General Fund"):
		settings.default_fund = "General Fund"
	settings.flags.ignore_mandatory = True
	settings.flags.ignore_permissions = True
	settings.save()
	clear_cache()

import frappe
from frappe import _

from ngo_connect.utils.settings import brand_name, setting_int

no_cache = 1

DAYS = [
	("mon", "Monday"),
	("tue", "Tuesday"),
	("wed", "Wednesday"),
	("thu", "Thursday"),
	("fri", "Friday"),
	("sat", "Saturday"),
	("sun", "Sunday"),
]


def get_context(context):
	context.no_cache = 1
	context.brand = brand_name()
	context.title = _("Volunteer with {0}").format(context.brand)
	context.enabled = bool(setting_int("volunteer_page_enabled", 1))
	context.skills = frappe.get_all("NGO Volunteer Skill", pluck="name", order_by="name")
	context.days = [(key, _(label)) for key, label in DAYS]
	return context

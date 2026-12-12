import frappe
from frappe import _

from ngo_connect.utils.portal import current_volunteer, time_text, volunteering
from ngo_connect.utils.settings import brand_name

no_cache = 1


def get_context(context):
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=/my-volunteering"
		raise frappe.Redirect
	context.no_cache = 1
	context.show_sidebar = True
	context.brand = brand_name()
	context.title = _("My Volunteering")
	volunteer = current_volunteer()
	context.data = volunteering(volunteer) if volunteer else None
	context.t = time_text
	return context

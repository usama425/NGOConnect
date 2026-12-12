import frappe
from frappe import _

from ngo_connect.utils.portal import current_donor, giving
from ngo_connect.utils.settings import brand_name

no_cache = 1


def get_context(context):
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=/my-giving"
		raise frappe.Redirect
	context.no_cache = 1
	context.show_sidebar = True
	context.brand = brand_name()
	context.title = _("My Giving")
	donor = current_donor()
	context.donor = (
		frappe.db.get_value(
			"NGO Donor", donor, ["name", "donor_name", "total_given", "currency"], as_dict=True
		)
		if donor
		else None
	)
	context.data = giving(donor) if donor else None
	return context

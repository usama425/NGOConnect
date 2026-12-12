# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from ngo_connect.utils import volunteer_ops


class NGOShift(Document):
	def validate(self):
		volunteer_ops.validate_shift(self)

	@frappe.whitelist()
	def complete(self):
		from ngo_connect.utils.roles import require_volunteering

		require_volunteering()
		return volunteer_ops.complete_shift(self)

	@frappe.whitelist()
	def suggest(self):
		return volunteer_ops.suggestions(self.name)

	@frappe.whitelist()
	def add_volunteer(self, volunteer: str):
		from ngo_connect.utils.roles import require_volunteering

		require_volunteering()
		volunteer_ops.sign_up(self.name, volunteer)

	@frappe.whitelist()
	def cancel_shift(self, reason: str):
		from ngo_connect.utils.roles import require_volunteering

		require_volunteering()
		if self.status == "Completed":
			frappe.throw(_("The shift has already happened."))
		self.status = "Cancelled"
		self.description = ((self.description or "") + "\n" + _("Cancelled: {0}").format(reason)).strip()
		self.save()

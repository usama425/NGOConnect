# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from ngo_connect.utils import volunteer_ops


class NGOVolunteer(Document):
	def validate(self):
		volunteer_ops.validate_volunteer(self)

	@frappe.whitelist()
	def approve(self):
		from ngo_connect.utils.roles import require_volunteering

		require_volunteering()
		return volunteer_ops.approve(self)

	@frappe.whitelist()
	def reject(self):
		from ngo_connect.utils.roles import require_volunteering

		require_volunteering()
		self.status = "Rejected"
		self.save()

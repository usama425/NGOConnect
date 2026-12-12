# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class NGOInteraction(Document):
	def validate(self):
		if not self.staff:
			self.staff = frappe.session.user

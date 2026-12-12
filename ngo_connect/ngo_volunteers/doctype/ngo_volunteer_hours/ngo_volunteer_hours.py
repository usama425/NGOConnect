# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from ngo_connect.utils import volunteer_ops


class NGOVolunteerHours(Document):
	def validate(self):
		volunteer_ops.validate_hours(self)

	def before_submit(self):
		self.approved_by = frappe.session.user

	def on_submit(self):
		volunteer_ops.hours_changed(self)

	def on_cancel(self):
		volunteer_ops.hours_changed(self)

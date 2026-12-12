# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from ngo_connect.utils import grant_ops


class NGOGrantExpense(Document):
	def validate(self):
		grant_ops.validate_expense(self)

	def on_submit(self):
		grant_ops.expense_changed(self)

	def on_cancel(self):
		grant_ops.expense_changed(self, cancelled=True)

	@frappe.whitelist()
	def approve_variance(self):
		from ngo_connect.utils.roles import require_manager

		require_manager()
		self.variance_approved_by = frappe.session.user
		self.save()

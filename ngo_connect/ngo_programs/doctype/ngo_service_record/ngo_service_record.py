# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from ngo_connect.utils import program_ops


class NGOServiceRecord(Document):
	def validate(self):
		if flt(self.quantity) <= 0:
			frappe.throw(_("The quantity must be positive."))
		if not self.project:
			self.project = frappe.db.get_value("NGO Beneficiary", self.beneficiary, "project")
		if not self.delivered_by:
			self.delivered_by = frappe.session.user

	def on_update(self):
		program_ops.refresh_project(self.project)

	def after_delete(self):
		program_ops.refresh_project(self.project)

# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from ngo_connect.utils.settings import default_currency


class NGOProject(Document):
	def validate(self):
		self.currency = self.currency or default_currency()
		if self.start_date and self.end_date and getdate(self.end_date) < getdate(self.start_date):
			frappe.throw(_("The project ends before it starts."))

	@frappe.whitelist()
	def recalculate(self):
		from ngo_connect.utils import program_ops

		program_ops.refresh_project(self.name)
		for name in frappe.get_all("NGO Indicator", filters={"project": self.name}, pluck="name"):
			doc = frappe.get_doc("NGO Indicator", name)
			program_ops.calculate(doc)
			doc.save()

# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate

from ngo_connect.utils import program_ops


class NGOIndicator(Document):
	def validate(self):
		if self.direction == "Decrease" and flt(self.target) > flt(self.baseline):
			frappe.throw(_("A decreasing indicator needs a target below its baseline."))
		if self.direction == "Increase" and flt(self.target) < flt(self.baseline):
			frappe.throw(_("An increasing indicator needs a target above its baseline."))
		ends = [getdate(r.period_end) for r in self.results]
		if len(ends) != len(set(ends)):
			frappe.throw(_("Two results have the same period end."))
		self.results.sort(key=lambda r: getdate(r.period_end))
		for i, row in enumerate(self.results, start=1):
			row.idx = i
		program_ops.evaluate(self)

	@frappe.whitelist()
	def calculate_now(self):
		if not program_ops.calculate(self):
			frappe.throw(_("This indicator is entered by hand."))
		self.save()

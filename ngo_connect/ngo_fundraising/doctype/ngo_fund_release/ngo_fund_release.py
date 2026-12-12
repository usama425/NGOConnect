# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from ngo_connect.utils.funds import refresh_fund
from ngo_connect.utils.settings import default_currency


class NGOFundRelease(Document):
	def validate(self):
		self.currency = self.currency or default_currency()
		if self.from_fund == self.to_fund:
			frappe.throw(_("Release into a different fund."))
		if flt(self.amount) <= 0:
			frappe.throw(_("The amount must be positive."))

	def before_submit(self):
		refresh_fund(self.from_fund)
		balance = flt(frappe.db.get_value("NGO Fund", self.from_fund, "balance"))
		if flt(self.amount) - balance > 0.005:
			frappe.throw(_("{0} only holds {1}.").format(self.from_fund, balance))

	def on_submit(self):
		refresh_fund(self.from_fund)
		refresh_fund(self.to_fund)

	def on_cancel(self):
		refresh_fund(self.from_fund)
		refresh_fund(self.to_fund)

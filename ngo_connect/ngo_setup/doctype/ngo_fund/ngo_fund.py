# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from ngo_connect.utils.grants import fund_balance
from ngo_connect.utils.settings import default_currency


class NGOFund(Document):
	def validate(self):
		self.currency = self.currency or default_currency()
		self.balance = fund_balance(
			self.opening_balance or 0,
			self.income_total or 0,
			self.expense_total or 0,
			self.released_out or 0,
			self.released_in or 0,
		)

	@frappe.whitelist()
	def recalculate(self):
		from ngo_connect.utils.funds import refresh_fund

		refresh_fund(self.name)

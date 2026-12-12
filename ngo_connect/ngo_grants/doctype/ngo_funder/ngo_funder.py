# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from ngo_connect.utils.settings import default_currency


class NGOFunder(Document):
	def validate(self):
		self.currency = self.currency or default_currency()

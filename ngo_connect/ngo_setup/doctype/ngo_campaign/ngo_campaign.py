# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from ngo_connect.utils.settings import default_currency


class NGOCampaign(Document):
	def validate(self):
		self.currency = self.currency or default_currency()
		if self.start_date and self.end_date and getdate(self.end_date) < getdate(self.start_date):
			frappe.throw(_("The campaign ends before it starts."))

	@frappe.whitelist()
	def recalculate(self):
		from ngo_connect.utils.funds import refresh_campaign

		refresh_campaign(self.name)

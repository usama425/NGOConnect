# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class NGOConnectSettings(Document):
	def validate(self):
		amounts = []
		for part in (self.suggested_amounts or "").split(","):
			part = part.strip()
			if not part:
				continue
			try:
				amounts.append(flt(part))
			except ValueError:
				frappe.throw(_("{0} is not an amount.").format(part))
		if any(a <= 0 for a in amounts):
			frappe.throw(_("Suggested amounts must be positive."))
		if (self.lapse_months or 0) < 1:
			self.lapse_months = 18

	def on_update(self):
		from ngo_connect.utils.settings import clear_cache

		clear_cache()

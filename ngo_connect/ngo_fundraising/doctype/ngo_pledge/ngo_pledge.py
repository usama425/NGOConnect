# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt

from ngo_connect.utils import fundraising
from ngo_connect.utils.settings import default_currency


class NGOPledge(Document):
	def validate(self):
		self.currency = self.currency or default_currency()
		if flt(self.total_amount) <= 0:
			frappe.throw(_("The pledged amount must be positive."))
		if self.frequency == "One-off":
			self.instalments = 1
		before = self.get_doc_before_save()
		changed = not before or any(
			before.get(f) != self.get(f) for f in ("total_amount", "instalments", "frequency", "start_date")
		)
		if not self.schedule or (changed and not flt(self.fulfilled_amount)):
			fundraising.build_schedule(self)
		total = sum(flt(r.amount) for r in self.schedule)
		if abs(total - flt(self.total_amount)) > 0.01:
			frappe.throw(
				_("The instalments add up to {0}, not the pledged {1}.").format(total, self.total_amount)
			)
		if cint(self.instalments) < 1:
			self.instalments = len(self.schedule)
		fundraising.apply_payments(self)

	@frappe.whitelist()
	def write_off(self, reason: str):
		from ngo_connect.utils.roles import require_fundraising

		require_fundraising()
		self.status = "Written Off"
		self.write_off_reason = reason
		self.save()

	@frappe.whitelist()
	def cancel_pledge(self, reason: str):
		from ngo_connect.utils.roles import require_fundraising

		require_fundraising()
		if flt(self.fulfilled_amount):
			frappe.throw(_("Gifts have been made against this pledge; write the rest off instead."))
		self.status = "Cancelled"
		self.write_off_reason = reason
		self.save()

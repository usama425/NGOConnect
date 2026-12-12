# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, getdate

from ngo_connect.utils import fundraising
from ngo_connect.utils.settings import default_currency, today


class NGORecurringDonation(Document):
	def validate(self):
		self.currency = self.currency or default_currency()
		if flt(self.amount) <= 0:
			frappe.throw(_("The amount must be positive."))
		if self.day_of_month and not 1 <= cint(self.day_of_month) <= 31:
			frappe.throw(_("The day of the month must be between 1 and 31."))
		if self.end_date and getdate(self.end_date) < getdate(self.start_date):
			frappe.throw(_("The gift ends before it starts."))
		before = self.get_doc_before_save()
		if not self.next_date or (
			before and any(before.get(f) != self.get(f) for f in ("start_date", "frequency", "day_of_month"))
		):
			self.next_date = fundraising.next_date(self)
		if self.status == "Active" and self.end_date and getdate(self.end_date) < getdate(today()):
			self.status = "Ended"

	@frappe.whitelist()
	def change_status(self, status: str, reason: str | None = None):
		from ngo_connect.utils.roles import require_fundraising

		require_fundraising()
		if status not in ("Active", "Paused", "Cancelled"):
			frappe.throw(_("Unknown status."))
		self.status = status
		if status == "Cancelled":
			self.cancel_reason = reason
		if status == "Active":
			self.next_date = fundraising.next_date(self)
		self.save()

	@frappe.whitelist()
	def make_due_gifts(self):
		from ngo_connect.utils.roles import require_fundraising

		require_fundraising()
		return fundraising.run_recurring()

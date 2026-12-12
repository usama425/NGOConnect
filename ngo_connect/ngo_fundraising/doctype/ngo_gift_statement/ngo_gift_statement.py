# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class NGOGiftStatement(Document):
	def validate(self):
		self.total_amount = sum(flt(r.amount) for r in self.lines)
		self.deductible_total = sum(flt(r.deductible_amount) for r in self.lines)

	@frappe.whitelist()
	def refresh_lines(self):
		from ngo_connect.utils.fundraising import build_statement

		if self.status == "Sent":
			frappe.throw(_("A sent statement cannot change; void it and make a new one."))
		return build_statement(self.donor, self.from_date)

	@frappe.whitelist()
	def send(self):
		from ngo_connect.utils.fundraising import send_statement
		from ngo_connect.utils.roles import require_fundraising

		require_fundraising()
		if not send_statement(self):
			frappe.throw(_("The donor has no email address."))

	@frappe.whitelist()
	def void(self, reason: str):
		from ngo_connect.utils.roles import require_fundraising

		require_fundraising()
		self.db_set("status", "Void")
		self.add_comment("Comment", _("Voided: {0}").format(reason))

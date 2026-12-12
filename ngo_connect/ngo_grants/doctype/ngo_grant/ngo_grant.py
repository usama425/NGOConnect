# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from ngo_connect.utils import grant_ops


class NGOGrant(Document):
	def validate(self):
		grant_ops.validate_grant(self)

	def on_update(self):
		grant_ops.after_save(self)

	def on_trash(self):
		if frappe.db.exists("NGO Grant Expense", {"grant": self.name, "docstatus": 1}):
			frappe.throw(_("The grant has expenses; close it instead."))
		frappe.db.delete("NGO Grant Report", {"grant": self.name, "status": "Due"})

	@frappe.whitelist()
	def receive_tranche(self, row: str, amount=None, received_date: str | None = None):
		from ngo_connect.utils.roles import require_grants

		require_grants()
		grant_ops.receive_tranche(self, row, amount, received_date)

	@frappe.whitelist()
	def request_tranche(self, row: str):
		from ngo_connect.utils.roles import require_grants

		require_grants()
		for t in self.tranches:
			if t.name == row and t.status != "Received":
				t.status = "Requested"
		self.save()

	@frappe.whitelist()
	def make_report_schedule(self):
		from ngo_connect.utils.roles import require_grants

		require_grants()
		if frappe.db.exists("NGO Grant Report", {"grant": self.name}):
			frappe.throw(_("The grant already has reports."))
		return grant_ops.make_reports(self)

	@frappe.whitelist()
	def budget_vs_actual(self):
		return grant_ops.budget_vs_actual(self.name)

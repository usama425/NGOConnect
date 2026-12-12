# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from ngo_connect.utils import grant_ops
from ngo_connect.utils.settings import today


class NGOGrantReport(Document):
	def validate(self):
		if getdate(self.period_to) < getdate(self.period_from):
			frappe.throw(_("The period ends before it starts."))
		if self.status not in ("Submitted", "Accepted"):
			grant_ops.report_figures(self)

	def on_update(self):
		self.update_grant()

	def after_delete(self):
		self.update_grant()

	def update_grant(self):
		if frappe.db.exists("NGO Grant", self.grant):
			due = frappe.db.get_value(
				"NGO Grant Report",
				{"grant": self.grant, "status": ["in", ["Due", "In Progress", "Revision Requested"]]},
				"min(due_date)",
			)
			frappe.db.set_value("NGO Grant", self.grant, "next_report_due", due, update_modified=False)

	@frappe.whitelist()
	def mark(self, status: str, feedback: str | None = None):
		from ngo_connect.utils.roles import require_grants

		require_grants()
		if status not in ("In Progress", "Submitted", "Accepted", "Revision Requested"):
			frappe.throw(_("Unknown status."))
		if status == "Submitted":
			if not self.narrative:
				frappe.throw(_("Write the narrative first."))
			grant_ops.report_figures(self)
			self.submitted_on = today()
			self.submitted_by = frappe.session.user
		if feedback:
			self.funder_feedback = feedback
		self.status = status
		self.save()

	@frappe.whitelist()
	def budget_vs_actual(self):
		return grant_ops.budget_vs_actual(self.grant, self.period_to)

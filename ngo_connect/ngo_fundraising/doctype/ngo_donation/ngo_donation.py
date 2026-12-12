# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from ngo_connect.utils import fundraising


class NGODonation(Document):
	def validate(self):
		fundraising.validate_donation(self)

	def on_submit(self):
		fundraising.on_submit(self)

	def on_cancel(self):
		fundraising.on_cancel(self)

	@frappe.whitelist()
	def refund(self, reason: str, refund_date: str | None = None):
		from ngo_connect.utils.roles import require_fundraising

		require_fundraising()
		fundraising.refund(self, reason, refund_date)

	@frappe.whitelist()
	def send_receipt(self):
		from ngo_connect.utils.notify import thank_you
		from ngo_connect.utils.roles import require_staff

		require_staff()
		if self.docstatus != 1:
			frappe.throw(_("Submit the donation first."))
		if not thank_you(self, force=True):
			frappe.throw(_("The donor has no email address."))

	# Frappe Payments app: called by the payment gateway once the donor has paid on /donate
	def on_payment_authorized(self, status=None):
		from ngo_connect.utils.payments import payment_authorized

		return payment_authorized(self, status)

	def get_payment_success_message(self):
		return _("Thank you! Your gift has been received. A receipt is on its way to your inbox.")

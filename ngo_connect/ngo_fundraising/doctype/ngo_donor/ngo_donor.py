# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from ngo_connect.utils.settings import default_currency, today


class NGODonor(Document):
	def validate(self):
		self.currency = self.currency or default_currency()
		if self.email:
			self.email = self.email.strip().lower()
		if self.employer == self.name:
			frappe.throw(_("A donor cannot be their own employer."))
		if self.employer and frappe.db.get_value("NGO Donor", self.employer, "donor_type") == "Individual":
			frappe.throw(_("The employer must be an organisation."))
		if (self.email_optin or self.post_optin or self.sms_optin) and not self.consent_date:
			self.consent_date = today()
		if self.do_not_contact:
			self.email_optin = self.post_optin = self.sms_optin = 0
			self.status = "Do Not Contact"
		elif self.status == "Do Not Contact":
			self.status = "Active" if self.last_gift_date else "Prospect"

	@frappe.whitelist()
	def find_duplicates(self):
		from ngo_connect.utils.dedupe import candidates

		others = frappe.get_all(
			"NGO Donor",
			filters={"name": ["!=", self.name]},
			fields=["name as id", "donor_name as name", "email", "phone", "postal_code"],
		)
		me = {
			"id": self.name,
			"name": self.donor_name,
			"email": self.email,
			"phone": self.phone,
			"postal_code": self.postal_code,
		}
		return candidates(me, others)[:10]

	@frappe.whitelist()
	def merge_into(self, target: str):
		"""Move every gift, pledge and note of this donor to another one and delete this record."""
		from ngo_connect.utils.fundraising import refresh_donor
		from ngo_connect.utils.roles import require_manager

		require_manager()
		if target == self.name:
			frappe.throw(_("Pick another donor."))
		frappe.rename_doc("NGO Donor", self.name, target, merge=True, force=True)
		refresh_donor(target)
		return target

	@frappe.whitelist()
	def recalculate(self):
		from ngo_connect.utils.fundraising import refresh_donor

		refresh_donor(self.name)

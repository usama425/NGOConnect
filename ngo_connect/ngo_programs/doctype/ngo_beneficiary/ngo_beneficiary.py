# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from ngo_connect.utils import program_ops


class NGOBeneficiary(Document):
	def validate(self):
		program_ops.validate_beneficiary(self)

	def on_update(self):
		program_ops.refresh_project(self.project)
		before = self.get_doc_before_save()
		if before and before.project != self.project:
			program_ops.refresh_project(before.project)

	def after_delete(self):
		program_ops.refresh_project(self.project)

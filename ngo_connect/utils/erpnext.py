"""Optional ERPNext accounting: account fields that exist only when ERPNext is installed, and draft
Journal Entries for gifts, grant tranches and grant expenses for the accountant to check and post."""

import frappe
from frappe import _
from frappe.utils import flt

from ngo_connect.utils.settings import has_erpnext, setting, setting_int


def get_custom_fields() -> dict:
	def acc(fieldname, label, insert_after, options="Account", **kw):
		return dict(
			{
				"fieldname": fieldname,
				"label": label,
				"fieldtype": "Link",
				"options": options,
				"insert_after": insert_after,
			},
			**kw,
		)

	return {
		"NGO Connect Settings": [
			{
				"fieldname": "accounting_tab",
				"label": "Accounting",
				"fieldtype": "Tab Break",
				"insert_after": "auto_approve_shift_hours",
			},
			{
				"fieldname": "make_journal_entries",
				"label": "Draft Journal Entries in ERPNext",
				"fieldtype": "Check",
				"default": "1",
				"insert_after": "accounting_tab",
				"description": "Received gifts, grant tranches and grant expenses each get a draft Journal Entry.",
			},
			acc("company", "Company", "make_journal_entries", "Company"),
			acc("cost_center", "Cost Center", "company", "Cost Center"),
			{"fieldname": "accounting_cb", "fieldtype": "Column Break", "insert_after": "cost_center"},
			acc("cash_account", "Bank or Cash Account for Gifts", "accounting_cb"),
			acc("income_account", "Default Donation Income Account", "cash_account"),
			acc("expense_credit_account", "Account Grant Expenses Are Paid From", "income_account"),
		],
		"NGO Fund": [
			{
				"fieldname": "accounting_section",
				"label": "Accounting",
				"fieldtype": "Section Break",
				"insert_after": "balance",
				"collapsible": 1,
			},
			acc("income_account", "Income Account", "accounting_section"),
			acc("expense_account", "Expense Account", "income_account"),
			acc("cost_center", "Cost Center", "expense_account", "Cost Center"),
		],
		"NGO Donation": [
			acc("journal_entry", "Journal Entry", "online_reference", "Journal Entry", read_only=1, no_copy=1)
		],
		"NGO Grant Expense": [
			acc(
				"journal_entry",
				"Journal Entry",
				"variance_approved_by",
				"Journal Entry",
				read_only=1,
				no_copy=1,
			)
		],
		"NGO Grant Tranche": [
			acc("journal_entry", "Journal Entry", "received_amount", "Journal Entry", read_only=1, no_copy=1)
		],
	}


def sync_custom_fields():
	if not has_erpnext():
		return
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

	create_custom_fields(get_custom_fields(), ignore_validate=True, update=True)


def enabled() -> bool:
	return has_erpnext() and bool(setting_int("make_journal_entries", 1)) and bool(setting("company"))


def fund_account(fund: str | None, field: str, default: str | None = None) -> str | None:
	value = (
		frappe.db.get_value("NGO Fund", fund, field)
		if fund and frappe.db.has_column("NGO Fund", field)
		else None
	)
	return value or default


def same_currency(currency: str | None) -> bool:
	company_currency = frappe.get_cached_value("Company", setting("company"), "default_currency")
	return not currency or currency == company_currency


def make_entry(posting_date, remark: str, rows: list[dict]):
	"""rows: [{"account", "debit"|"credit", "cost_center"}] → a draft Journal Entry, or None when an
	account is missing."""
	if any(not r.get("account") for r in rows):
		return None
	je = frappe.get_doc(
		{
			"doctype": "Journal Entry",
			"voucher_type": "Journal Entry",
			"company": setting("company"),
			"posting_date": posting_date,
			"user_remark": remark,
			"accounts": [
				{
					"account": r["account"],
					"debit_in_account_currency": flt(r.get("debit")),
					"credit_in_account_currency": flt(r.get("credit")),
					"cost_center": r.get("cost_center") or setting("cost_center"),
				}
				for r in rows
			],
		}
	)
	je.flags.ignore_permissions = True
	je.insert()
	return je


def note(doc, message: str) -> None:
	doc.add_comment("Comment", message)


def donation_entry(doc) -> None:
	if not enabled() or doc.mode == "In Kind":
		return
	if not same_currency(doc.currency):
		note(doc, _("No journal entry: the gift is in {0}, not the company currency.").format(doc.currency))
		return
	from ngo_connect.utils.funds import donation_fund

	default_income = setting("income_account")
	credits: dict = {}
	rest = flt(doc.amount)
	for row in doc.allocations:
		key = (
			fund_account(row.fund, "income_account", default_income),
			fund_account(row.fund, "cost_center"),
		)
		credits[key] = credits.get(key, 0) + flt(row.amount)
		rest -= flt(row.amount)
	if rest > 0.005:
		fund = donation_fund(doc)
		key = (fund_account(fund, "income_account", default_income), fund_account(fund, "cost_center"))
		credits[key] = credits.get(key, 0) + rest
	rows = [{"account": setting("cash_account"), "debit": doc.amount}]
	rows += [{"account": a, "credit": amount, "cost_center": cc} for (a, cc), amount in credits.items()]
	je = make_entry(
		doc.donation_date, _("Donation {0} from {1}").format(doc.name, doc.donor_name or doc.donor), rows
	)
	if je:
		doc.db_set("journal_entry", je.name)
	else:
		note(doc, _("No journal entry: set the gift and income accounts in NGO Connect Settings."))


def tranche_entry(grant, row) -> None:
	if not enabled() or not same_currency(grant.currency):
		return
	rows = [
		{"account": setting("cash_account"), "debit": row.received_amount},
		{
			"account": fund_account(grant.fund, "income_account", setting("income_account")),
			"credit": row.received_amount,
			"cost_center": fund_account(grant.fund, "cost_center"),
		},
	]
	je = make_entry(row.received_date, _("Grant {0} tranche from {1}").format(grant.name, grant.funder), rows)
	if je:
		frappe.db.set_value("NGO Grant Tranche", row.name, "journal_entry", je.name, update_modified=False)


def expense_entry(doc) -> None:
	if not enabled() or not same_currency(doc.currency):
		return
	fund = frappe.db.get_value("NGO Grant", doc.grant, "fund")
	cost_center = fund_account(fund, "cost_center")
	rows = [
		{"account": fund_account(fund, "expense_account"), "debit": doc.amount, "cost_center": cost_center},
		{"account": setting("expense_credit_account"), "credit": doc.amount, "cost_center": cost_center},
	]
	je = make_entry(
		doc.expense_date, _("Grant {0}: {1}").format(doc.grant, doc.description or doc.category), rows
	)
	if je:
		doc.db_set("journal_entry", je.name)
	else:
		note(doc, _("No journal entry: set the fund expense account and the paying account."))


def cancel_entry(doc) -> None:
	"""Remove the draft entry of a cancelled document; a posted one must be cancelled by the accountant."""
	name = doc.get("journal_entry")
	if not name or not frappe.db.exists("Journal Entry", name):
		return
	if frappe.db.get_value("Journal Entry", name, "docstatus") == 0:
		doc.db_set("journal_entry", None)
		frappe.delete_doc("Journal Entry", name, ignore_permissions=True)
	else:
		frappe.msgprint(
			_("Journal Entry {0} is already posted; cancel it in Accounting.").format(name),
			alert=True,
			indicator="orange",
		)

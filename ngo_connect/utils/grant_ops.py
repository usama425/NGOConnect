"""Grants on the database: award, budget position, tranches, expenses against budget lines and reports."""

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate

from ngo_connect.utils import grants as calc
from ngo_connect.utils.funds import refresh_fund
from ngo_connect.utils.settings import default_currency, today

LIVE = ("Awarded", "Active")


def spent_by_category(grant: str, exclude: str | None = None) -> dict:
	rows = frappe.db.sql(
		"""select category, sum(amount) from `tabNGO Grant Expense`
		where grant = %s and docstatus = 1 and name != %s group by category""",
		(grant, exclude or ""),
	)
	return {c: flt(a) for c, a in rows}


def validate_grant(doc) -> None:
	doc.currency = doc.currency or default_currency()
	seen = set()
	for line in doc.budget:
		if line.category in seen:
			frappe.throw(
				_("Budget line {0} is there twice; put the details in one line.").format(_(line.category))
			)
		seen.add(line.category)
	doc.budget_total = sum(flt(line.budget_amount) for line in doc.budget)
	if doc.status in LIVE:
		if not flt(doc.amount_awarded):
			frappe.throw(_("Enter the amount awarded."))
		if not (doc.start_date and doc.end_date):
			frappe.throw(_("Enter the grant period."))
	if doc.start_date and doc.end_date and getdate(doc.end_date) <= getdate(doc.start_date):
		frappe.throw(_("The grant ends before it starts."))
	if flt(doc.amount_awarded) and doc.budget_total - flt(doc.amount_awarded) > 0.005:
		frappe.throw(
			_("The budget ({0}) is more than the award ({1}).").format(doc.budget_total, doc.amount_awarded)
		)
	indirect, allowed, ok = calc.indirect_check(
		[{"category": line.category, "amount": flt(line.budget_amount)} for line in doc.budget],
		flt(doc.indirect_rate),
	)
	if not ok:
		frappe.throw(
			_("Indirect costs ({0}) are above the {1}% the funder allows ({2}).").format(
				indirect, doc.indirect_rate, allowed
			)
		)
	tranche_total = sum(flt(t.amount) for t in doc.tranches)
	if flt(doc.amount_awarded) and tranche_total - flt(doc.amount_awarded) > 0.005:
		frappe.throw(_("The tranches add up to {0}, more than the award.").format(tranche_total))
	position(doc)


def position(doc) -> None:
	day = getdate(today())
	spent = spent_by_category(doc.name) if not doc.is_new() else {}
	for line in doc.budget:
		line.spent_amount = spent.get(line.category, 0)
		s = calc.line_status(flt(line.budget_amount), flt(line.spent_amount), flt(doc.allowed_variance))
		line.variance, line.variance_pct, line.line_status = s["variance"], s["variance_pct"], s["status"]
	for t in doc.tranches:
		t.status = calc.tranche_status(
			t.status == "Received", getdate(t.due_date), day, t.status == "Requested"
		)
	doc.spent_to_date = sum(spent.values())
	doc.received_to_date = sum(flt(t.received_amount) for t in doc.tranches if t.status == "Received")
	doc.balance = flt(doc.amount_awarded) - doc.spent_to_date
	if doc.start_date and doc.end_date:
		p = calc.pace(
			doc.spent_to_date,
			flt(doc.budget_total) or flt(doc.amount_awarded),
			getdate(doc.start_date),
			getdate(doc.end_date),
			day,
		)
		doc.time_elapsed, doc.spend_rate = p["time_pct"], p["spend_pct"]
		doc.spending_status = p["status"] if doc.status in LIVE else ""
	if not doc.is_new():
		doc.next_report_due = next_report_due(doc.name)


def next_report_due(grant: str):
	return frappe.db.sql(
		"""select min(due_date) from `tabNGO Grant Report`
		where grant = %s and status in ('Due', 'In Progress', 'Revision Requested')""",
		grant,
	)[0][0]


def after_save(doc) -> None:
	if doc.status in LIVE:
		if not doc.fund:
			fund = frappe.get_doc(
				{
					"doctype": "NGO Fund",
					"fund_name": f"{doc.title} ({doc.name})"[:140],
					"fund_type": "Restricted",
					"program": doc.program,
					"purpose": _("Restricted to grant {0} from {1}.").format(doc.name, doc.funder),
				}
			)
			fund.insert(ignore_permissions=True)
			doc.db_set("fund", fund.name)
		if not frappe.db.exists("NGO Grant Report", {"grant": doc.name}):
			make_reports(doc)
	refresh_fund(doc.fund)
	refresh_funder(doc.funder)


def make_reports(doc) -> int:
	plan = calc.report_schedule(
		getdate(doc.start_date),
		getdate(doc.end_date),
		doc.report_frequency,
		cint(doc.report_due_days) or 30,
		cint(doc.final_report_days) or 60,
	)
	for row in plan:
		frappe.get_doc(dict(row, doctype="NGO Grant Report", grant=doc.name, status="Due")).insert(
			ignore_permissions=True
		)
	return len(plan)


def refresh_funder(funder: str | None) -> None:
	if not funder:
		return
	row = frappe.db.sql(
		"""select count(*), sum(amount_awarded) from `tabNGO Grant`
		where funder = %s and status in ('Awarded', 'Active', 'Closed')""",
		funder,
	)[0]
	frappe.db.set_value(
		"NGO Funder",
		funder,
		{"grants_awarded": row[0] or 0, "total_awarded": flt(row[1])},
		update_modified=False,
	)


def refresh_grant(name: str) -> None:
	grant = frappe.get_doc("NGO Grant", name)
	grant.flags.ignore_permissions = True
	grant.save()


def receive_tranche(grant, row_name: str, amount=None, received_date=None) -> None:
	row = next((t for t in grant.tranches if t.name == row_name), None)
	if not row:
		frappe.throw(_("Tranche not found."))
	if row.status == "Received":
		frappe.throw(_("This tranche has already been received."))
	row.status = "Received"
	row.received_amount = flt(amount) or flt(row.amount)
	row.received_date = getdate(received_date or today())
	grant.save()
	from ngo_connect.utils.erpnext import tranche_entry

	tranche_entry(grant, row)


# ----------------------------------------------------------------------------- expenses


def validate_expense(doc) -> None:
	grant = frappe.db.get_value(
		"NGO Grant",
		doc.grant,
		["status", "start_date", "end_date", "allowed_variance", "currency"],
		as_dict=True,
	)
	doc.currency = grant.currency or default_currency()
	if grant.status not in LIVE:
		frappe.throw(
			_("Grant {0} is {1}; only awarded or active grants take expenses.").format(
				doc.grant, _(grant.status)
			)
		)
	if flt(doc.amount) <= 0:
		frappe.throw(_("The amount must be positive."))
	day = getdate(doc.expense_date)
	before = grant.start_date and day < getdate(grant.start_date)
	after = grant.end_date and day > getdate(grant.end_date)
	if before or after:
		frappe.throw(_("{0} is outside the grant period.").format(frappe.utils.formatdate(day)))
	budget = frappe.db.get_value(
		"NGO Grant Budget Line", {"parent": doc.grant, "category": doc.category}, "budget_amount"
	)
	if budget is None:
		frappe.throw(_("Grant {0} has no {1} budget line.").format(doc.grant, _(doc.category)))
	spent = spent_by_category(doc.grant, exclude=doc.name).get(doc.category, 0)
	if (
		not calc.can_charge(flt(budget), spent, flt(doc.amount), flt(grant.allowed_variance))
		and not doc.variance_approved_by
	):
		frappe.throw(
			_(
				"This takes {0} to {1} of a {2} budget, beyond the {3}% variance the funder allows. An NGO Manager must approve it."
			).format(_(doc.category), spent + flt(doc.amount), budget, grant.allowed_variance),
			title=_("Over Budget"),
		)


def expense_changed(doc, cancelled: bool = False) -> None:
	refresh_grant(doc.grant)
	refresh_fund(frappe.db.get_value("NGO Grant", doc.grant, "fund"))
	from ngo_connect.utils.erpnext import cancel_entry, expense_entry

	if cancelled:
		cancel_entry(doc)
	else:
		expense_entry(doc)


# ----------------------------------------------------------------------------- reports


def report_figures(doc) -> None:
	doc.spent_in_period = flt(
		frappe.db.sql(
			"""select sum(amount) from `tabNGO Grant Expense` where grant = %s and docstatus = 1
			and expense_date between %s and %s""",
			(doc.grant, doc.period_from, doc.period_to),
		)[0][0]
	)
	doc.spent_to_date = flt(
		frappe.db.sql(
			"select sum(amount) from `tabNGO Grant Expense` where grant = %s and docstatus = 1 and expense_date <= %s",
			(doc.grant, doc.period_to),
		)[0][0]
	)
	doc.received_to_date = flt(
		frappe.db.sql(
			"""select sum(received_amount) from `tabNGO Grant Tranche` where parent = %s and parenttype = 'NGO Grant'
			and status = 'Received' and received_date <= %s""",
			(doc.grant, doc.period_to),
		)[0][0]
	)
	doc.currency = frappe.db.get_value("NGO Grant", doc.grant, "currency")


def budget_vs_actual(grant: str, to_date=None) -> list[dict]:
	"""Budget lines with what was spent up to a date, for reports and the financial print."""
	doc = frappe.get_doc("NGO Grant", grant)
	spent = dict(
		frappe.db.sql(
			"""select category, sum(amount) from `tabNGO Grant Expense` where grant = %s and docstatus = 1
			and expense_date <= %s group by category""",
			(grant, to_date or "2999-12-31"),
		)
	)
	out = []
	for line in doc.budget:
		s = calc.line_status(
			flt(line.budget_amount), flt(spent.get(line.category)), flt(doc.allowed_variance)
		)
		out.append(
			{
				"category": line.category,
				"description": line.description,
				"budget": flt(line.budget_amount),
				"spent": flt(spent.get(line.category)),
				"remaining": flt(line.budget_amount) - flt(spent.get(line.category)),
				**s,
			}
		)
	return out

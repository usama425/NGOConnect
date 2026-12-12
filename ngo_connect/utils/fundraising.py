"""Donations and donors: validation, receipts, refunds, matching gifts, donor statistics, RFM segments,
pledges, recurring gifts and annual gift statements."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, getdate, now_datetime

from ngo_connect.utils import donors as analytics
from ngo_connect.utils import schedules
from ngo_connect.utils.funds import donation_fund, funds_of_donation, refresh_campaign, refresh_fund
from ngo_connect.utils.settings import default_currency, setting, setting_float, setting_int, today

# ----------------------------------------------------------------------------- donations


def validate_donation(doc) -> None:
	doc.currency = doc.currency or default_currency()
	if flt(doc.amount) <= 0:
		frappe.throw(_("The amount must be positive."))
	allocated = 0.0
	for row in doc.allocations:
		if flt(row.amount) <= 0:
			frappe.throw(_("Allocation row {0}: the amount must be positive.").format(row.idx))
		allocated += flt(row.amount)
	if allocated - flt(doc.amount) > 0.005:
		frappe.throw(_("The allocations add up to {0}, more than the gift.").format(allocated))
	if not doc.fund:
		doc.fund = donation_fund(doc)
	wants = frappe.db.get_value("NGO Donor", doc.donor, "wants_receipts") if doc.donor else 0
	doc.deductible_amount = schedules.deductible(flt(doc.amount), flt(doc.benefit_value)) if wants else 0
	for field, doctype in (("pledge", "NGO Pledge"), ("recurring_donation", "NGO Recurring Donation")):
		if doc.get(field) and frappe.db.get_value(doctype, doc.get(field), "donor") != doc.donor:
			frappe.throw(_("{0} {1} belongs to another donor.").format(_(doctype), doc.get(field)))
	if doc.matching_for:
		employee = frappe.db.get_value("NGO Donation", doc.matching_for, "donor")
		if frappe.db.get_value("NGO Donor", employee, "employer") != doc.donor:
			frappe.throw(
				_("{0} is not the employer of the donor of {1}.").format(doc.donor, doc.matching_for)
			)
	if doc.docstatus == 0 and doc.status not in ("Pending Payment",):
		doc.status = "Draft"


def receipt_number(doc) -> str | None:
	if not setting_int("tax_receipts", 1) or flt(doc.deductible_amount) <= 0:
		return None
	if flt(doc.deductible_amount) < setting_float("minimum_receipt_amount", 0):
		return None
	from frappe.model.naming import make_autoname

	return make_autoname(f"{setting('receipt_prefix') or 'RCPT-'}.YYYY.-.#####")


def on_submit(doc) -> None:
	updates = {"status": "Received"}
	number = receipt_number(doc)
	if number:
		updates["receipt_number"] = number
	doc.db_set(updates)
	refresh_after(doc)
	make_matching_gift(doc)
	if setting_int("send_thank_you", 1) and not doc.flags.skip_thank_you:
		from ngo_connect.utils.notify import thank_you

		thank_you(doc)
	from ngo_connect.utils.erpnext import donation_entry

	donation_entry(doc)


def on_cancel(doc) -> None:
	doc.db_set("status", "Refunded" if doc.refund_reason else "Cancelled")
	refresh_after(doc)
	from ngo_connect.utils.erpnext import cancel_entry

	cancel_entry(doc)


def refresh_after(doc) -> None:
	refresh_donor(doc.donor)
	refresh_campaign(doc.campaign)
	for fund in funds_of_donation(doc):
		refresh_fund(fund)
	if doc.pledge:
		refresh_pledge(doc.pledge)
	if doc.recurring_donation:
		refresh_recurring(doc.recurring_donation)


def refund(doc, reason: str, refund_date=None) -> None:
	if doc.docstatus != 1:
		frappe.throw(_("Only received gifts can be refunded."))
	doc.db_set({"refund_reason": reason, "refund_date": getdate(refund_date or today())})
	doc.reload()
	doc.cancel()


def make_matching_gift(doc):
	"""A draft gift from the donor's employer that matches this one, within the employer's yearly cap."""
	if doc.matching_for:
		return None
	employer = frappe.db.get_value("NGO Donor", doc.donor, "employer")
	if not employer:
		return None
	ratio, cap = frappe.db.get_value("NGO Donor", employer, ["matching_ratio", "matching_cap"])
	if not flt(ratio):
		return None
	start, end, _label = schedules.fiscal_year(
		getdate(doc.donation_date), cint(setting("fiscal_year_start_month") or 1)
	)
	used = frappe.db.sql(
		"""select sum(m.amount) from `tabNGO Donation` m join `tabNGO Donation` e on e.name = m.matching_for
		where m.donor = %s and e.donor = %s and m.docstatus < 2 and m.donation_date between %s and %s""",
		(employer, doc.donor, start, end),
	)[0][0]
	amount = schedules.matching_amount(flt(doc.amount), flt(ratio), flt(used), flt(cap))
	if amount <= 0:
		return None
	match = frappe.get_doc(
		{
			"doctype": "NGO Donation",
			"donor": employer,
			"donation_date": doc.donation_date,
			"amount": amount,
			"currency": doc.currency,
			"mode": "Other",
			"campaign": doc.campaign,
			"fund": doc.fund,
			"matching_for": doc.name,
		}
	)
	match.insert(ignore_permissions=True)
	return match.name


# ----------------------------------------------------------------------------- donors


def refresh_donor(name: str | None) -> None:
	if not name or not frappe.db.exists("NGO Donor", name):
		return
	gifts = frappe.get_all(
		"NGO Donation",
		filters={"donor": name, "docstatus": 1, "status": "Received"},
		fields=["donation_date", "amount"],
		order_by="donation_date asc",
	)
	day = getdate(today())
	start_month = cint(setting("fiscal_year_start_month") or 1)
	this_start, this_end, _l = schedules.fiscal_year(day, start_month)
	last_start, last_end, _l = schedules.fiscal_year(add_days(this_start, -1), start_month)
	s = analytics.summary([flt(g.amount) for g in gifts])
	last_date = getdate(gifts[-1].donation_date) if gifts else None
	do_not_contact = frappe.db.get_value("NGO Donor", name, "do_not_contact")
	status = (
		"Do Not Contact"
		if do_not_contact
		else analytics.donor_status(last_date, day, setting_int("lapse_months", 18))
	)
	frappe.db.set_value(
		"NGO Donor",
		name,
		{
			"first_gift_date": gifts[0].donation_date if gifts else None,
			"last_gift_date": last_date,
			"gift_count": s["gift_count"],
			"total_given": s["total"],
			"largest_gift": s["largest"],
			"average_gift": s["average"],
			"given_this_year": sum(
				flt(g.amount) for g in gifts if this_start <= getdate(g.donation_date) <= this_end
			),
			"given_last_year": sum(
				flt(g.amount) for g in gifts if last_start <= getdate(g.donation_date) <= last_end
			),
			"status": status,
		},
		update_modified=False,
	)


def refresh_segments() -> int:
	"""RFM scores rank donors against each other, so they are recomputed for everyone at once."""
	rows = frappe.get_all(
		"NGO Donor",
		filters={"last_gift_date": ["is", "set"]},
		fields=["name", "last_gift_date", "gift_count", "total_given as total"],
	)
	for r in rows:
		r.last_gift_date = getdate(r.last_gift_date)
	scored = analytics.rfm(rows, getdate(today()))
	for r in scored:
		frappe.db.set_value(
			"NGO Donor", r["name"], {"segment": r["segment"], "rfm_score": r["score"]}, update_modified=False
		)
	day = getdate(today())
	for d in frappe.get_all("NGO Donor", fields=["name", "last_gift_date", "do_not_contact", "status"]):
		status = (
			"Do Not Contact"
			if d.do_not_contact
			else analytics.donor_status(
				getdate(d.last_gift_date) if d.last_gift_date else None, day, setting_int("lapse_months", 18)
			)
		)
		if status != d.status:
			frappe.db.set_value("NGO Donor", d.name, "status", status, update_modified=False)
	return len(scored)


# ----------------------------------------------------------------------------- pledges


def build_schedule(pledge) -> None:
	plan = schedules.pledge_schedule(
		flt(pledge.total_amount),
		max(1, cint(pledge.instalments)),
		pledge.frequency,
		getdate(pledge.start_date),
	)
	pledge.set("schedule", [])
	for due, amount in plan:
		pledge.append("schedule", {"due_date": due, "amount": amount, "paid_amount": 0, "status": "Due"})


def apply_payments(pledge) -> None:
	paid = flt(
		frappe.db.sql(
			"""select sum(amount) from `tabNGO Donation` where pledge = %s and docstatus = 1 and status = 'Received'""",
			pledge.name or "",
		)[0][0]
	)
	rows = [
		{"due_date": getdate(r.due_date), "amount": flt(r.amount), "paid": 0, "row": r}
		for r in pledge.schedule
	]
	allocated, _left = schedules.allocate(rows, paid)
	day = getdate(today())
	for a in allocated:
		a["row"].paid_amount = a["paid"]
		a["row"].status = schedules.instalment_status(a["amount"], a["paid"], a["due_date"], day)
	pledge.fulfilled_amount = min(paid, flt(pledge.total_amount))
	pledge.outstanding_amount = max(0.0, flt(pledge.total_amount) - paid)
	open_rows = [r for r in pledge.schedule if r.status != "Paid"]
	pledge.next_due_date = min((getdate(r.due_date) for r in open_rows), default=None)
	if pledge.status in ("Open", "Fulfilled"):
		pledge.status = "Fulfilled" if pledge.outstanding_amount <= 0.005 else "Open"


def refresh_pledge(name: str) -> None:
	pledge = frappe.get_doc("NGO Pledge", name)
	pledge.flags.ignore_permissions = True
	pledge.save()


# ----------------------------------------------------------------------------- recurring gifts


def next_date(rec, after=None):
	after = getdate(after or max(getdate(today()), getdate(rec.start_date)))
	return schedules.next_recurring(
		rec.frequency, getdate(rec.start_date), after, cint(rec.day_of_month) or None
	)


def refresh_recurring(name: str) -> None:
	row = frappe.db.sql(
		"""select count(*), sum(amount) from `tabNGO Donation`
		where recurring_donation = %s and docstatus = 1 and status = 'Received'""",
		name,
	)[0]
	frappe.db.set_value(
		"NGO Recurring Donation",
		name,
		{"gifts_made": row[0] or 0, "total_given": flt(row[1])},
		update_modified=False,
	)


def run_recurring(day=None) -> list[str]:
	"""Draft gifts for every active recurring donation that is due, then move each to its next date. The
	treasurer submits them when the bank confirms the collection."""
	day = getdate(day or today())
	made = []
	for name in frappe.get_all(
		"NGO Recurring Donation", filters={"status": "Active", "next_date": ["<=", day]}, pluck="name"
	):
		rec = frappe.get_doc("NGO Recurring Donation", name)
		guard = 0
		while rec.next_date and getdate(rec.next_date) <= day and guard < 24:
			guard += 1
			if rec.end_date and getdate(rec.next_date) > getdate(rec.end_date):
				rec.status = "Ended"
				break
			if not frappe.db.exists(
				"NGO Donation", {"recurring_donation": rec.name, "donation_date": rec.next_date}
			):
				gift = frappe.get_doc(
					{
						"doctype": "NGO Donation",
						"donor": rec.donor,
						"donation_date": rec.next_date,
						"amount": rec.amount,
						"currency": rec.currency,
						"mode": rec.mode,
						"campaign": rec.campaign,
						"fund": rec.fund,
						"recurring_donation": rec.name,
						"reference_no": rec.mandate_reference,
						"source": "Recurring",
					}
				)
				gift.insert(ignore_permissions=True)
				rec.last_donation = gift.name
				made.append(gift.name)
			rec.next_date = next_date(rec, add_days(rec.next_date, 1))
		rec.flags.ignore_permissions = True
		rec.save()
	return made


# ----------------------------------------------------------------------------- annual statements


def build_statement(donor: str, any_day) -> str | None:
	start, end, label = schedules.fiscal_year(getdate(any_day), cint(setting("fiscal_year_start_month") or 1))
	gifts = frappe.get_all(
		"NGO Donation",
		filters={
			"donor": donor,
			"docstatus": 1,
			"status": "Received",
			"donation_date": ["between", [start, end]],
		},
		fields=["name", "donation_date", "fund", "amount", "deductible_amount", "currency"],
		order_by="donation_date asc",
	)
	if not gifts:
		return None
	name = frappe.db.get_value(
		"NGO Gift Statement", {"donor": donor, "fiscal_year": label, "status": ["!=", "Void"]}
	)
	doc = frappe.get_doc("NGO Gift Statement", name) if name else frappe.new_doc("NGO Gift Statement")
	if doc.status == "Sent":
		return doc.name
	doc.update(
		{
			"donor": donor,
			"fiscal_year": label,
			"from_date": start,
			"to_date": end,
			"currency": gifts[0].currency,
		}
	)
	doc.set("lines", [])
	for g in gifts:
		doc.append(
			"lines",
			{
				"donation": g.name,
				"donation_date": g.donation_date,
				"fund": g.fund,
				"amount": g.amount,
				"deductible_amount": g.deductible_amount,
			},
		)
	doc.flags.ignore_permissions = True
	doc.save()
	return doc.name


def build_statements(any_day, send: bool = False) -> dict:
	start, end, label = schedules.fiscal_year(getdate(any_day), cint(setting("fiscal_year_start_month") or 1))
	donors_ = frappe.db.sql(
		"""select distinct d.donor from `tabNGO Donation` d join `tabNGO Donor` n on n.name = d.donor
		where d.docstatus = 1 and d.status = 'Received' and d.donation_date between %s and %s and n.wants_receipts = 1""",
		(start, end),
		pluck=True,
	)
	built, sent = 0, 0
	for donor in donors_:
		name = build_statement(donor, any_day)
		if not name:
			continue
		built += 1
		if send:
			doc = frappe.get_doc("NGO Gift Statement", name)
			if doc.status != "Sent" and send_statement(doc):
				sent += 1
	return {"fiscal_year": label, "built": built, "sent": sent}


def send_statement(doc) -> bool:
	from ngo_connect.utils.notify import statement_email

	if not statement_email(doc):
		return False
	doc.db_set({"status": "Sent", "sent_on": now_datetime()})
	return True

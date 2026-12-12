"""Programmes on the database: project reach, beneficiaries and indicators that calculate themselves."""

import calendar
from datetime import date

import frappe
from frappe import _
from frappe.utils import flt, getdate

from ngo_connect.utils import grants as calc
from ngo_connect.utils import programs
from ngo_connect.utils.settings import today


def refresh_project(name: str | None) -> None:
	if not name or not frappe.db.exists("NGO Project", name):
		return
	frappe.db.set_value(
		"NGO Project",
		name,
		{
			"active_beneficiaries": frappe.db.count("NGO Beneficiary", {"project": name, "status": "Active"}),
			"beneficiaries_served": frappe.db.count("NGO Beneficiary", {"project": name}),
			"services_delivered": flt(
				frappe.db.sql("select sum(quantity) from `tabNGO Service Record` where project = %s", name)[
					0
				][0]
			),
			"volunteer_hours": flt(
				frappe.db.sql(
					"select sum(hours) from `tabNGO Volunteer Hours` where project = %s and docstatus = 1",
					name,
				)[0][0]
			),
		},
		update_modified=False,
	)


def period_end(day: date, frequency: str) -> date:
	if frequency == "Monthly":
		month = day.month
	elif frequency == "Quarterly":
		month = ((day.month - 1) // 3 + 1) * 3
	else:
		month = 12
	return date(day.year, month, calendar.monthrange(day.year, month)[1])


def measure(indicator, day: date) -> float | None:
	project = indicator.project
	source = indicator.source
	if source == "Active Beneficiaries":
		return frappe.db.count(
			"NGO Beneficiary", {"project": project, "status": "Active", "enrolled_on": ["<=", day]}
		)
	if source == "Beneficiaries Enrolled":
		return frappe.db.count("NGO Beneficiary", {"project": project, "enrolled_on": ["<=", day]})
	if source == "Services Delivered":
		params = {"project": project, "day": day, "type": indicator.service_type or ""}
		condition = " and service_type = %(type)s" if indicator.service_type else ""
		return flt(
			frappe.db.sql(
				f"""select sum(quantity) from `tabNGO Service Record`
				where project = %(project)s and service_date <= %(day)s{condition}""",
				params,
			)[0][0]
		)
	if source == "Volunteer Hours":
		return flt(
			frappe.db.sql(
				"""select sum(hours) from `tabNGO Volunteer Hours`
				where project = %s and docstatus = 1 and work_date <= %s""",
				(project, day),
			)[0][0]
		)
	return None


def evaluate(indicator) -> None:
	"""Latest value, progress to target and RAG (against the share of the project time gone)."""
	rows = sorted(indicator.results, key=lambda r: getdate(r.period_end))
	latest = flt(rows[-1].value) if rows else None
	indicator.latest_value = latest or 0
	pct = programs.progress(flt(indicator.baseline), flt(indicator.target), latest)
	indicator.progress = pct or 0
	start, end = frappe.db.get_value("NGO Project", indicator.project, ["start_date", "end_date"]) or (
		None,
		None,
	)
	time_pct = calc.elapsed_pct(getdate(start), getdate(end), getdate(today())) if start and end else None
	indicator.rag_status = programs.rag(pct, time_pct)


def calculate(indicator, day=None) -> bool:
	"""Add or update this period's calculated result. Returns False for manual indicators."""
	if indicator.source == "Manual":
		return False
	day = getdate(day or today())
	value = measure(indicator, day)
	end = period_end(day, indicator.frequency)
	row = next((r for r in indicator.results if getdate(r.period_end) == end), None)
	if row and not row.auto:
		return False  # a value typed in by hand wins
	if not row:
		row = indicator.append("results", {"period_end": end, "auto": 1})
	row.value = value
	row.auto = 1
	return True


def calculate_all(day=None) -> int:
	count = 0
	for name in frappe.get_all("NGO Indicator", filters={"source": ["!=", "Manual"]}, pluck="name"):
		doc = frappe.get_doc("NGO Indicator", name)
		if calculate(doc, day):
			doc.flags.ignore_permissions = True
			doc.save()
			count += 1
	return count


def validate_beneficiary(doc) -> None:
	doc.age = programs.age(getdate(doc.date_of_birth) if doc.date_of_birth else None, getdate(today())) or 0
	if not doc.consent_given:
		frappe.throw(_("Record the person's consent before saving their details."))
	if doc.status == "Active":
		doc.exit_date = None
	elif not doc.exit_date:
		doc.exit_date = today()

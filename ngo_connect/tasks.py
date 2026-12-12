"""Nightly NGO Connect work: recurring gifts, donor segments, indicators, grant positions and reminders."""

import frappe

from ngo_connect.utils.settings import today


def daily():
	steps = (
		("recurring gifts", recurring),
		("donor segments", segments),
		("grants", grants),
		("indicators", indicators),
		("campaigns", campaigns),
		("reminders", reminders),
	)
	for label, step in steps:
		try:
			step()
			if not frappe.flags.in_test:
				frappe.db.commit()
		except Exception:
			if not frappe.flags.in_test:
				frappe.db.rollback()
			frappe.log_error(title=f"NGO Connect daily: {label}")
			if frappe.flags.in_test:
				raise


def recurring():
	from ngo_connect.utils.fundraising import run_recurring

	return run_recurring()


def segments():
	from ngo_connect.utils.fundraising import refresh_segments

	return refresh_segments()


def grants():
	"""Tranche statuses and spending pace move with the calendar."""
	from ngo_connect.utils.grant_ops import refresh_grant

	for name in frappe.get_all("NGO Grant", filters={"status": ["in", ["Awarded", "Active"]]}, pluck="name"):
		refresh_grant(name)


def indicators():
	from ngo_connect.utils.program_ops import calculate_all

	return calculate_all()


def campaigns():
	for name in frappe.get_all(
		"NGO Campaign", filters={"status": "Active", "end_date": ["<", today()]}, pluck="name"
	):
		frappe.db.set_value("NGO Campaign", name, "status", "Completed")


def reminders():
	from ngo_connect.utils import notify

	notify.pledge_reminders()
	notify.report_reminders()
	notify.check_reminders()
	notify.shift_reminders()

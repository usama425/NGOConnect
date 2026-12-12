"""NGO Connect roles and the checks every endpoint makes."""

import frappe
from frappe import _

MANAGER = "NGO Manager"
FUNDRAISER = "NGO Fundraiser"
GRANTS = "NGO Grants Officer"
PROGRAMS = "NGO Program Officer"
COORDINATOR = "NGO Volunteer Coordinator"
VOLUNTEER = "NGO Volunteer"
DONOR = "NGO Donor"
STAFF = (MANAGER, FUNDRAISER, GRANTS, PROGRAMS, COORDINATOR)

# (role, desk access)
ROLES = [
	(MANAGER, 1),
	(FUNDRAISER, 1),
	(GRANTS, 1),
	(PROGRAMS, 1),
	(COORDINATOR, 1),
	(VOLUNTEER, 0),
	(DONOR, 0),
]


def roles(user: str | None = None) -> set[str]:
	return set(frappe.get_roles(user or frappe.session.user))


def has_any(*wanted, user: str | None = None) -> bool:
	mine = roles(user)
	return "System Manager" in mine or bool(mine & set(wanted))


def is_manager(user: str | None = None) -> bool:
	return has_any(MANAGER, user=user)


def is_staff(user: str | None = None) -> bool:
	return has_any(*STAFF, user=user)


def require(*wanted) -> None:
	if not has_any(*wanted):
		frappe.throw(
			_("You need one of these roles: {0}.").format(", ".join(_(r) for r in wanted)),
			frappe.PermissionError,
		)


def require_staff() -> None:
	require(*STAFF)


def require_manager() -> None:
	require(MANAGER)


def require_fundraising() -> None:
	require(MANAGER, FUNDRAISER)


def require_grants() -> None:
	require(MANAGER, GRANTS)


def require_programs() -> None:
	require(MANAGER, PROGRAMS)


def require_volunteering() -> None:
	require(MANAGER, COORDINATOR)


def has_app_permission() -> bool:
	return is_staff()

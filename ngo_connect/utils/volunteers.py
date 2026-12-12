"""Volunteer scheduling with no Frappe imports: shift hours, overlaps, matching volunteers to shifts,
background check validity and the value of volunteer time."""

from datetime import date, datetime, time, timedelta

from ngo_connect.utils.schedules import add_months

WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def as_time(value) -> time:
	"""Frappe gives Time fields as timedelta or 'HH:MM:SS' strings."""
	if isinstance(value, time):
		return value
	if isinstance(value, timedelta):
		seconds = int(value.total_seconds()) % 86400
		return time(seconds // 3600, seconds % 3600 // 60, seconds % 60)
	parts = [int(float(p)) for p in str(value).split(":")]
	parts += [0] * (3 - len(parts))
	return time(parts[0] % 24, parts[1], parts[2])


def span(day: date, start, end) -> tuple[datetime, datetime]:
	"""Start and end datetimes of a shift; an end before the start means the shift runs past midnight."""
	s = datetime.combine(day, as_time(start))
	e = datetime.combine(day, as_time(end))
	if e <= s:
		e += timedelta(days=1)
	return s, e


def shift_hours(day: date, start, end) -> float:
	s, e = span(day, start, end)
	return round((e - s).total_seconds() / 3600, 2)


def overlaps(a: tuple[datetime, datetime], b: tuple[datetime, datetime]) -> bool:
	return a[0] < b[1] and b[0] < a[1]


def time_slot(start) -> str:
	hour = as_time(start).hour
	if hour < 12:
		return "Mornings"
	if hour < 17:
		return "Afternoons"
	return "Evenings"


def check_expiry(checked_on: date | None, months: int) -> date | None:
	return add_months(checked_on, months) if checked_on and months else None


def check_valid(status: str, expires: date | None, on: date) -> bool:
	return status == "Cleared" and (not expires or expires >= on)


def match(volunteer: dict, shift: dict) -> dict:
	"""How well a volunteer fits a shift, 0-100, with the reasons.

	volunteer: {skills: set, days: set of 'mon'..'sun', time_pref, check_status, check_expires, busy: [(s, e)]}
	shift: {date, start, end, skills: set, requires_check}
	Ineligible (score 0): needs a cleared check they do not have, or already busy at that time.
	"""
	reasons = []
	day = shift["date"]
	window = span(day, shift["start"], shift["end"])
	if shift.get("requires_check") and not check_valid(
		volunteer.get("check_status") or "", volunteer.get("check_expires"), day
	):
		return {"score": 0, "eligible": False, "reasons": ["needs a cleared background check"]}
	if any(overlaps(window, busy) for busy in volunteer.get("busy") or []):
		return {"score": 0, "eligible": False, "reasons": ["already on another shift"]}
	score = 0.0
	wanted = set(shift.get("skills") or [])
	if wanted:
		have = wanted & set(volunteer.get("skills") or [])
		score += 50.0 * len(have) / len(wanted)
		if have:
			reasons.append(f"skills: {', '.join(sorted(have))}")
	else:
		score += 50.0
	weekday = WEEKDAYS[day.weekday()]
	days = set(volunteer.get("days") or [])
	if not days or weekday in days:
		score += 30.0
		reasons.append("available that day")
	pref = volunteer.get("time_pref") or "Any"
	if pref in ("Any", time_slot(shift["start"])):
		score += 20.0
		reasons.append("prefers that time")
	return {"score": round(score), "eligible": True, "reasons": reasons}


def fill_status(needed: int, filled: int) -> str:
	if needed and filled >= needed:
		return "Full"
	return "Open"


def hours_value(hours: float, rate: float) -> float:
	return round(hours * (rate or 0), 2)

"""Programme monitoring with no Frappe imports: indicator progress, RAG status and ages."""

from datetime import date


def progress(baseline: float, target: float, actual: float | None) -> float | None:
	"""Share of the way from baseline to target, in percent. Works for indicators that should fall
	(target below baseline) as well as rise. None when nothing has been measured."""
	if actual is None:
		return None
	if target == baseline:
		return 100.0 if actual == target else 0.0
	return round(100.0 * (actual - baseline) / (target - baseline), 1)


def rag(progress_pct: float | None, time_pct: float | None = None) -> str:
	"""Green when progress keeps up with the time gone (within 10 points), Amber within 25, else Red.
	Without dates: Green from 90%, Amber from 60%."""
	if progress_pct is None:
		return ""
	if time_pct is None:
		return "Green" if progress_pct >= 90 else ("Amber" if progress_pct >= 60 else "Red")
	gap = time_pct - progress_pct
	if gap <= 10:
		return "Green"
	if gap <= 25:
		return "Amber"
	return "Red"


def age(born: date | None, today: date) -> int | None:
	if not born:
		return None
	return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


AGE_BANDS = [(5, "0-4"), (18, "5-17"), (25, "18-24"), (60, "25-59"), (None, "60+")]


def age_band(years: int | None) -> str:
	if years is None:
		return "Unknown"
	for upper, label in AGE_BANDS:
		if upper is None or years < upper:
			return label
	return AGE_BANDS[-1][1]

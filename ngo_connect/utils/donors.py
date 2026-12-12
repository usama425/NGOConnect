"""Donor analytics with no Frappe imports: RFM scores and segments, LYBUNT/SYBUNT, retention, status,
gift ranges and year-on-year movement."""

from datetime import date

GIFT_RANGES = [
	(100, "Under 100"),
	(500, "100 - 499"),
	(1000, "500 - 999"),
	(5000, "1,000 - 4,999"),
	(25000, "5,000 - 24,999"),
	(None, "25,000 and over"),
]


def quintile_scores(values: list[float], higher_is_better: bool = True) -> list[int]:
	"""Score each value 1-5 by its rank: the share of values strictly worse than it, in fifths. Ties share
	a score, so a list where everyone is equal scores 1 for all."""
	n = len(values)
	if not n:
		return []
	out = []
	for v in values:
		worse = sum(1 for x in values if (x < v if higher_is_better else x > v))
		out.append(min(5, 1 + int(5 * worse / n)))
	return out


def rfm(donors: list[dict], today: date) -> list[dict]:
	"""donors: [{"name", "last_gift_date", "gift_count", "total"}] → each with r, f, m and a segment.
	Donors who never gave are left out."""
	givers = [d for d in donors if d.get("last_gift_date")]
	recency = [(today - d["last_gift_date"]).days for d in givers]
	r = quintile_scores(recency, higher_is_better=False)
	f = quintile_scores([d.get("gift_count") or 0 for d in givers])
	m = quintile_scores([d.get("total") or 0 for d in givers])
	out = []
	for d, rs, fs, ms in zip(givers, r, f, m, strict=True):
		out.append(dict(d, r=rs, f=fs, m=ms, score=f"{rs}{fs}{ms}", segment=segment(rs, fs, ms)))
	return out


def segment(r: int, f: int, m: int) -> str:
	if r >= 4 and f >= 4 and m >= 4:
		return "Champions"
	if r <= 2 and f >= 4 and m >= 4:
		return "Cannot Lose"
	if r <= 2 and f >= 3:
		return "At Risk"
	if f >= 4 and r >= 3:
		return "Loyal"
	if r >= 4 and f == 1:
		return "New"
	if r >= 3 and f >= 2:
		return "Potential Loyal"
	if r == 1 and f == 1:
		return "Lost"
	if r <= 2:
		return "Hibernating"
	return "Needs Attention"


def giving_status(gift_years: set[int], this_year: int) -> str:
	"""Current (gave this year), LYBUNT (last year but not this year), SYBUNT (some earlier year but
	not last or this year) or Never."""
	if this_year in gift_years:
		return "Current"
	if this_year - 1 in gift_years:
		return "LYBUNT"
	if any(y < this_year - 1 for y in gift_years):
		return "SYBUNT"
	return "Never"


def retention(years_by_donor: dict[str, set[int]], year: int) -> dict:
	"""Donor movement into a year: retained, new, reactivated and lapsed donors and the retention rate
	(share of last year's donors who gave again)."""
	last = {d for d, ys in years_by_donor.items() if year - 1 in ys}
	this = {d for d, ys in years_by_donor.items() if year in ys}
	earlier = {d for d, ys in years_by_donor.items() if any(y < year - 1 for y in ys)}
	retained = last & this
	new = {d for d in this - last if not any(y < year for y in years_by_donor[d])}
	reactivated = (this - last) & earlier
	return {
		"last_year": len(last),
		"this_year": len(this),
		"retained": len(retained),
		"new": len(new),
		"reactivated": len(reactivated),
		"lapsed": len(last - this),
		"retention_rate": 100.0 * len(retained) / len(last) if last else None,
	}


def donor_status(last_gift_date: date | None, today: date, lapse_months: int = 18) -> str:
	if not last_gift_date:
		return "Prospect"
	months = (today.year - last_gift_date.year) * 12 + today.month - last_gift_date.month
	if today.day < last_gift_date.day:
		months -= 1
	return "Lapsed" if months >= lapse_months else "Active"


def gift_range(amount: float) -> str:
	for upper, label in GIFT_RANGES:
		if upper is None or amount < upper:
			return label
	return GIFT_RANGES[-1][1]


def movement(this_year: float, last_year: float) -> str:
	if this_year and not last_year:
		return "New or Reactivated"
	if last_year and not this_year:
		return "Lapsed"
	if not this_year and not last_year:
		return "None"
	if this_year > last_year:
		return "Upgraded"
	if this_year < last_year:
		return "Downgraded"
	return "Same"


def summary(amounts: list[float]) -> dict:
	"""Count, total, largest, average and first/last of a donor's gifts (amounts in date order)."""
	if not amounts:
		return {"gift_count": 0, "total": 0.0, "largest": 0.0, "average": 0.0}
	return {
		"gift_count": len(amounts),
		"total": round(sum(amounts), 2),
		"largest": max(amounts),
		"average": round(sum(amounts) / len(amounts), 2),
	}

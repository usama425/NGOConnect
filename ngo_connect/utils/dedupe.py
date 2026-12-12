"""Finding duplicate donors with no Frappe imports: normalised emails, phones and names, and a score."""

import re
from difflib import SequenceMatcher

TITLES = {"mr", "mrs", "ms", "miss", "dr", "prof", "sir", "rev", "mx"}


def norm_email(email: str | None) -> str:
	return (email or "").strip().lower()


def norm_phone(phone: str | None) -> str:
	"""Digits only, compared on the last nine so country prefixes do not matter."""
	digits = re.sub(r"\D", "", phone or "")
	return digits[-9:] if len(digits) >= 7 else ""


def norm_name(name: str | None) -> str:
	words = re.sub(r"[^\w\s]", " ", (name or "").lower()).split()
	return " ".join(sorted(w for w in words if w not in TITLES))


def similarity(a: str, b: str) -> float:
	if not a or not b:
		return 0.0
	return SequenceMatcher(None, a, b).ratio()


def score(a: dict, b: dict) -> tuple[int, str]:
	"""(0-100, why) for two donors {name, email, phone, postal_code}."""
	if norm_email(a.get("email")) and norm_email(a.get("email")) == norm_email(b.get("email")):
		return 100, "same email"
	if norm_phone(a.get("phone")) and norm_phone(a.get("phone")) == norm_phone(b.get("phone")):
		return 90, "same phone"
	name = similarity(norm_name(a.get("name")), norm_name(b.get("name")))
	value = 80 * name
	why = f"names {round(100 * name)}% alike"
	pa = (a.get("postal_code") or "").replace(" ", "").lower()
	pb = (b.get("postal_code") or "").replace(" ", "").lower()
	if pa and pa == pb:
		value += 15
		why += ", same postal code"
	return round(value), why


def candidates(target: dict, others: list[dict], threshold: int = 75) -> list[dict]:
	out = []
	for other in others:
		if other.get("id") and other.get("id") == target.get("id"):
			continue
		s, why = score(target, other)
		if s >= threshold:
			out.append(dict(other, score=s, why=why))
	return sorted(out, key=lambda r: -r["score"])

"""Demo data: funds, campaigns, two years of gifts from forty donors (with an employer that matches gifts),
a pledge, recurring gifts, a grant with budget, tranches, expenses and reports, a water project with
beneficiaries, services and indicators, and volunteers with past and upcoming shifts.

Everything goes through the real controllers. Thank-you emails are not sent for demo gifts."""

import random
from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import add_days, add_months, getdate, nowdate

from ngo_connect.utils.settings import clear_cache

FIRST = [
	"Ana",
	"Ben",
	"Chloe",
	"Dev",
	"Ella",
	"Farid",
	"Grace",
	"Hugo",
	"Isla",
	"Jon",
	"Kemi",
	"Leo",
	"Maya",
	"Nico",
	"Omar",
	"Priya",
	"Quinn",
	"Rosa",
	"Sam",
	"Tara",
]
LAST = ["Ruiz", "Okafor", "Patel", "Smith", "Nguyen", "Haddad", "Kowalski", "Mensah", "Larsen", "Costa"]


def load() -> str:
	if frappe.db.exists("NGO Campaign", "Spring Appeal"):
		return _("The demo data is already there.")
	rng = random.Random(21)
	today = getdate(nowdate())
	clear_cache()
	funds()
	campaigns(today)
	donors = make_donors(rng)
	gifts = make_gifts(rng, donors, today)
	pledge_and_recurring(rng, donors, today)
	grant(rng, today)
	program(rng, today)
	volunteers(rng, today)
	from ngo_connect.utils.fundraising import build_statements, refresh_segments
	from ngo_connect.utils.program_ops import calculate_all

	refresh_segments()
	calculate_all()
	build_statements(add_days(today.replace(month=1, day=1), -1))
	clear_cache()
	return _("Demo data created: {0} donors, {1} gifts, a grant, a project and volunteers.").format(
		len(donors), gifts
	)


def first(doctype: str, filters=None) -> str | None:
	return frappe.db.get_value(doctype, filters or {}, "name")


def insert(doc: dict):
	d = frappe.get_doc(doc)
	d.insert(ignore_permissions=True)
	return d


def funds():
	insert(
		{
			"doctype": "NGO Fund",
			"fund_name": "Clean Water Fund",
			"fund_type": "Restricted",
			"purpose": "Wells and water points only.",
		}
	)
	insert(
		{"doctype": "NGO Fund", "fund_name": "Endowment", "fund_type": "Endowment", "opening_balance": 250000}
	)


def campaigns(today):
	year = today.year
	insert(
		{
			"doctype": "NGO Campaign",
			"campaign_name": "Spring Appeal",
			"campaign_type": "Direct Mail",
			"start_date": f"{year}-03-01",
			"end_date": f"{year}-05-31",
			"goal": 40000,
			"cost": 3500,
			"status": "Active" if today.month < 6 else "Completed",
		}
	)
	insert(
		{
			"doctype": "NGO Campaign",
			"campaign_name": "Winter Gala",
			"campaign_type": "Event",
			"start_date": f"{year - 1}-12-01",
			"end_date": f"{year - 1}-12-15",
			"goal": 25000,
			"cost": 9000,
			"status": "Completed",
		}
	)
	insert(
		{
			"doctype": "NGO Campaign",
			"campaign_name": "Water for All",
			"campaign_type": "Online",
			"fund": "Clean Water Fund",
			"start_date": f"{year - 1}-01-01",
			"goal": 60000,
			"status": "Active",
			"show_on_donation_page": 1,
			"description": "Every 30 gives a family clean water for a year.",
		}
	)


def make_donors(rng) -> list[str]:
	group = insert(
		{
			"doctype": "NGO Donor",
			"donor_name": "Northwind Traders",
			"donor_type": "Corporate",
			"email": "giving@northwind.example.com",
			"matching_ratio": 1,
			"matching_cap": 1000,
		}
	).name
	names = [group]
	names.append(
		insert(
			{
				"doctype": "NGO Donor",
				"donor_name": "Riverside Community Foundation",
				"donor_type": "Foundation",
				"email": "grants@riverside.example.com",
			}
		).name
	)
	for i in range(40):
		full = f"{FIRST[i % len(FIRST)]} {LAST[(i * 7) % len(LAST)]}"
		names.append(
			insert(
				{
					"doctype": "NGO Donor",
					"donor_name": full,
					"donor_type": "Individual",
					"email": f"{full.lower().replace(' ', '.')}{i}@example.com",
					"email_optin": 1 if rng.random() < 0.6 else 0,
					"city": rng.choice(["Leeds", "York", "Hull", "Bradford"]),
					"wants_receipts": 1 if rng.random() < 0.8 else 0,
					"employer": group if i % 9 == 0 else None,
				}
			).name
		)
	return names


def gift(donor, day, amount, campaign=None, fund=None, mode="Bank Transfer", **kw):
	d = frappe.get_doc(
		dict(
			{
				"doctype": "NGO Donation",
				"donor": donor,
				"donation_date": day,
				"amount": amount,
				"campaign": campaign,
				"fund": fund,
				"mode": mode,
			},
			**kw,
		)
	)
	d.flags.skip_thank_you = True
	d.insert(ignore_permissions=True)
	d.flags.skip_thank_you = True
	d.submit()
	return d


def make_gifts(rng, donors, today) -> int:
	count = 0
	individuals = donors[2:]
	for i, donor in enumerate(individuals):
		loyal = i % 4 != 3  # a quarter of donors gave only in the first year
		for _n in range(rng.randint(1, 6)):
			day = today - timedelta(days=rng.randint(30 if loyal else 400, 720))
			campaign = rng.choice(
				[
					None,
					"Water for All",
					"Spring Appeal" if day.month in (3, 4, 5) and day.year == today.year else None,
				]
			)
			amount = rng.choice([10, 25, 25, 50, 50, 100, 250]) * (5 if i % 13 == 0 else 1)
			gift(donor, day, amount, campaign, mode=rng.choice(["Bank Transfer", "Card", "Cheque", "Online"]))
			count += 1
	gift(donors[1], today - timedelta(days=200), 15000, fund="Clean Water Fund", reference_no="RCF-2201")
	gift(donors[0], today - timedelta(days=95), 5000)
	for donor in individuals[:6]:
		gift(donor, add_days(f"{today.year - 1}-12-10", 0), 150, "Winter Gala", mode="Card", benefit_value=40)
		count += 1
	return count + 2


def pledge_and_recurring(rng, donors, today):
	donor = donors[5]
	pledge = insert(
		{
			"doctype": "NGO Pledge",
			"donor": donor,
			"total_amount": 2000,
			"frequency": "Quarterly",
			"instalments": 4,
			"start_date": add_months(today, -7),
			"campaign": "Water for All",
		}
	)
	for row in pledge.schedule[:2]:
		gift(donor, row.due_date, row.amount, "Water for All", pledge=pledge.name)
	for donor in donors[10:15]:
		rec = insert(
			{
				"doctype": "NGO Recurring Donation",
				"donor": donor,
				"amount": rng.choice([10, 15, 20, 30]),
				"frequency": "Monthly",
				"start_date": add_months(today, -8),
				"mode": "Direct Debit",
				"fund": "General Fund",
			}
		)
		for m in range(8, 0, -1):
			gift(
				donor,
				add_months(rec.start_date, 8 - m),
				rec.amount,
				fund="General Fund",
				mode="Direct Debit",
				recurring_donation=rec.name,
			)


def grant(rng, today):
	insert(
		{
			"doctype": "NGO Funder",
			"funder_name": "Blue Planet Foundation",
			"funder_type": "Foundation",
			"email": "programs@blueplanet.example.com",
		}
	)
	start = today.replace(month=1, day=1)
	program_name = insert({"doctype": "NGO Program", "program_name": "Water and Sanitation"}).name
	project = insert(
		{
			"doctype": "NGO Project",
			"project_name": "Village Wells",
			"program": program_name,
			"start_date": start,
			"end_date": start.replace(month=12, day=31),
			"location": "Northern district",
			"target_beneficiaries": 60,
		}
	).name
	g = insert(
		{
			"doctype": "NGO Grant",
			"title": "Village Wells",
			"funder": "Blue Planet Foundation",
			"program": program_name,
			"project": project,
			"status": "Active",
			"currency": frappe.db.get_single_value("NGO Connect Settings", "currency"),
			"application_date": add_days(start, -90),
			"decision_date": add_days(start, -30),
			"amount_requested": 55000,
			"amount_awarded": 50000,
			"start_date": start,
			"end_date": start.replace(month=12, day=31),
			"indirect_rate": 10,
			"report_frequency": "Quarterly",
			"budget": [
				{"category": "Personnel", "description": "Field engineer", "budget_amount": 20000},
				{"category": "Equipment", "description": "Pumps and pipes", "budget_amount": 18000},
				{"category": "Travel", "description": "Site visits", "budget_amount": 4000},
				{"category": "Supplies", "description": "Training materials", "budget_amount": 3500},
				{"category": "Indirect", "description": "Office share", "budget_amount": 4500},
			],
			"tranches": [
				{"due_date": start, "amount": 25000, "condition": "Signed agreement"},
				{
					"due_date": start.replace(month=7, day=1),
					"amount": 15000,
					"condition": "First report accepted",
				},
				{"due_date": start.replace(month=12, day=1), "amount": 10000, "condition": "Final report"},
			],
		}
	)
	g.receive_tranche(g.tranches[0].name, 25000, add_days(start, 10))
	for i in range(8):
		day = add_days(start, 20 + i * 35)
		if getdate(day) > today:
			break
		category = ["Personnel", "Equipment", "Travel", "Supplies"][i % 4]
		e = insert(
			{
				"doctype": "NGO Grant Expense",
				"grant": g.name,
				"category": category,
				"expense_date": day,
				"amount": rng.choice([800, 1500, 2400, 3100]),
				"description": f"{category} for month {i + 1}",
				"payee": "Local supplier",
				"project": project,
			}
		)
		e.submit()
	first_report = frappe.get_all(
		"NGO Grant Report", filters={"grant": g.name}, order_by="due_date asc", pluck="name", limit=1
	)
	if (
		first_report
		and getdate(frappe.db.get_value("NGO Grant Report", first_report[0], "period_to")) < today
	):
		rep = frappe.get_doc("NGO Grant Report", first_report[0])
		rep.narrative = "<p>Two wells drilled and handed over to village water committees.</p>"
		rep.achievements = "Two wells, 48 households connected, one committee trained."
		rep.save()
		rep.mark("Submitted")
		rep.reload()
		rep.mark("Accepted", "Good progress, thank you.")


def program(rng, today):
	project = "Village Wells"
	start = today.replace(month=1, day=1)
	for i in range(30):
		enrolled = add_days(start, rng.randint(0, max(1, (today - start).days)))
		b = insert(
			{
				"doctype": "NGO Beneficiary",
				"full_name": f"{FIRST[(i * 3) % len(FIRST)]} {LAST[i % len(LAST)]}",
				"gender": rng.choice(["Female", "Male"]),
				"date_of_birth": add_days(today, -rng.randint(365 * 5, 365 * 70)),
				"project": project,
				"enrolled_on": enrolled,
				"household_size": rng.randint(2, 8),
				"location": rng.choice(["Kibo", "Moshi", "Usa River"]),
				"consent_given": 1,
				"consent_date": enrolled,
			}
		)
		for _n in range(rng.randint(1, 4)):
			insert(
				{
					"doctype": "NGO Service Record",
					"beneficiary": b.name,
					"service_date": min(getdate(add_days(enrolled, rng.randint(0, 60))), today),
					"service_type": rng.choice(["Water point access", "Hygiene training"]),
					"quantity": 1,
				}
			)
	insert(
		{
			"doctype": "NGO Indicator",
			"indicator_name": "People enrolled",
			"project": project,
			"level": "Output",
			"unit": "People",
			"baseline": 0,
			"target": 60,
			"source": "Beneficiaries Enrolled",
			"frequency": "Quarterly",
		}
	)
	insert(
		{
			"doctype": "NGO Indicator",
			"indicator_name": "Hygiene sessions delivered",
			"project": project,
			"level": "Output",
			"unit": "Sessions",
			"baseline": 0,
			"target": 80,
			"source": "Services Delivered",
			"service_type": "Hygiene training",
			"frequency": "Quarterly",
		}
	)
	results = [{"period_end": start.replace(month=3, day=31), "value": 34}]
	if today.month > 6:
		results.append({"period_end": start.replace(month=6, day=30), "value": 26})
	insert(
		{
			"doctype": "NGO Indicator",
			"indicator_name": "Children missing school for water collection (%)",
			"project": project,
			"level": "Outcome",
			"unit": "%",
			"baseline": 40,
			"target": 10,
			"direction": "Decrease",
			"frequency": "Quarterly",
			"results": results,
		}
	)


def volunteers(rng, today):
	people = []
	skills = frappe.get_all("NGO Volunteer Skill", pluck="name")
	for i in range(9):
		name = f"{FIRST[(i * 5 + 2) % len(FIRST)]} {LAST[(i * 3 + 1) % len(LAST)]}"
		v = insert(
			{
				"doctype": "NGO Volunteer",
				"volunteer_name": name,
				"email": f"vol.{name.lower().replace(' ', '.')}{i}@example.com",
				"status": "Applicant" if i == 8 else "Active",
				"joined_on": add_days(today, -rng.randint(60, 600)) if i != 8 else None,
				"skills": [{"skill": s} for s in rng.sample(skills, 2)] if skills else [],
				"time_preference": rng.choice(["Any", "Mornings", "Evenings"]),
				"background_check": "Cleared" if i % 2 == 0 else "Not Required",
				"check_date": add_days(today, -300) if i % 2 == 0 else None,
				**{f"avail_{d}": 1 for d in rng.sample(["mon", "tue", "wed", "thu", "fri", "sat", "sun"], 3)},
			}
		)
		if i != 8:
			people.append(v.name)
	for week in range(-6, 3):
		day = add_days(today, week * 7 - (today.weekday() - 5) % 7)
		needed = 3
		chosen = rng.sample(people, needed)
		shift = insert(
			{
				"doctype": "NGO Shift",
				"title": "Saturday food bank",
				"project": "Village Wells" if week % 2 else None,
				"shift_date": day,
				"start_time": "09:00:00",
				"end_time": "13:00:00",
				"volunteers_needed": needed,
				"location": "Community hall",
				"signups": [
					{"volunteer": v, "status": "Signed Up"}
					for v in (chosen if getdate(day) < today else chosen[:2])
				],
			}
		)
		if getdate(day) < today:
			for row in shift.signups:
				row.status = "No Show" if rng.random() < 0.1 else "Attended"
			shift.save()
			shift.complete()

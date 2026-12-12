"""Integration tests for NGO Connect (need a site):
bench --site <site> run-tests --app ngo_connect --module ngo_connect.tests.test_ngo_connect"""

import frappe
from frappe.utils import add_days, add_months, getdate, nowdate

try:
	from frappe.tests import IntegrationTestCase
except ImportError:  # Frappe v14
	from frappe.tests.utils import FrappeTestCase as IntegrationTestCase

from ngo_connect.utils import fundraising, grant_ops, payments, portal, program_ops, volunteer_ops
from ngo_connect.utils.settings import clear_cache


def donor(name="_NC Test Donor", **kw):
	existing = frappe.db.get_value("NGO Donor", {"donor_name": name})
	if existing:
		return existing
	doc = {
		"doctype": "NGO Donor",
		"donor_name": name,
		"email": f"{name.lower().replace(' ', '.')}@test.example.com",
		"wants_receipts": 1,
	}
	doc.update(kw)
	return frappe.get_doc(doc).insert().name


def fund(name, fund_type="Restricted"):
	if not frappe.db.exists("NGO Fund", name):
		frappe.get_doc({"doctype": "NGO Fund", "fund_name": name, "fund_type": fund_type}).insert()
	return name


def give(donor_name, amount, **kw):
	doc = frappe.get_doc(
		dict(
			{"doctype": "NGO Donation", "donor": donor_name, "amount": amount, "donation_date": nowdate()},
			**kw,
		)
	)
	doc.flags.skip_thank_you = True
	doc.insert()
	doc.flags.skip_thank_you = True
	doc.submit()
	return doc


class NGOTestCase(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		clear_cache()
		self.addCleanup(clear_cache)


class TestDonations(NGOTestCase):
	def test_receipt_fund_and_donor_totals(self):
		d = donor()
		gift = give(d, 120, benefit_value=20, fund=fund("_NC Water"))
		self.assertEqual(gift.status, "Received")
		self.assertEqual(gift.deductible_amount, 100)
		self.assertTrue(gift.receipt_number)
		row = frappe.db.get_value("NGO Donor", d, ["total_given", "gift_count", "status"], as_dict=True)
		self.assertGreaterEqual(row.total_given, 120)
		self.assertEqual(row.status, "Active")
		self.assertGreaterEqual(frappe.db.get_value("NGO Fund", "_NC Water", "income_total"), 120)

	def test_allocations_cannot_exceed_the_gift(self):
		doc = frappe.get_doc(
			{
				"doctype": "NGO Donation",
				"donor": donor(),
				"amount": 50,
				"allocations": [{"fund": fund("_NC Water"), "amount": 60}],
			}
		)
		with self.assertRaises(frappe.ValidationError):
			doc.insert()

	def test_split_gift_credits_both_funds(self):
		a, b = fund("_NC Split A"), fund("_NC Split B")
		give(donor(), 100, fund=a, allocations=[{"fund": b, "amount": 30}])
		self.assertEqual(frappe.db.get_value("NGO Fund", a, "income_total"), 70)
		self.assertEqual(frappe.db.get_value("NGO Fund", b, "income_total"), 30)

	def test_refund(self):
		gift = give(donor("_NC Refund Donor"), 40)
		gift.refund("Card dispute")
		self.assertEqual(frappe.db.get_value("NGO Donation", gift.name, "status"), "Refunded")
		self.assertEqual(frappe.db.get_value("NGO Donor", gift.donor, "total_given"), 0)

	def test_employer_matches_within_cap(self):
		employer = donor("_NC Employer", donor_type="Corporate", matching_ratio=1, matching_cap=100)
		staff = donor("_NC Employee", employer=employer)
		first = give(staff, 80)
		second = give(staff, 80)
		matches = frappe.get_all(
			"NGO Donation", filters={"matching_for": ["in", [first.name, second.name]]}, fields=["amount"]
		)
		self.assertEqual(sorted(m.amount for m in matches), [20, 80])


class TestPledgesAndRecurring(NGOTestCase):
	def test_pledge_paid_oldest_first(self):
		d = donor("_NC Pledger")
		pledge = frappe.get_doc(
			{
				"doctype": "NGO Pledge",
				"donor": d,
				"total_amount": 1000,
				"frequency": "Quarterly",
				"instalments": 4,
				"start_date": add_months(nowdate(), -6),
			}
		).insert()
		self.assertEqual(len(pledge.schedule), 4)
		give(d, 300, pledge=pledge.name)
		pledge.reload()
		self.assertEqual(pledge.schedule[0].status, "Paid")
		self.assertEqual(pledge.schedule[1].paid_amount, 50)
		self.assertEqual(pledge.outstanding_amount, 700)
		give(d, 700, pledge=pledge.name)
		self.assertEqual(frappe.db.get_value("NGO Pledge", pledge.name, "status"), "Fulfilled")

	def test_recurring_makes_draft_gifts(self):
		d = donor("_NC Monthly")
		rec = frappe.get_doc(
			{
				"doctype": "NGO Recurring Donation",
				"donor": d,
				"amount": 15,
				"frequency": "Monthly",
				"start_date": add_days(nowdate(), -40),
			}
		).insert()
		frappe.db.set_value("NGO Recurring Donation", rec.name, "next_date", add_days(nowdate(), -40))
		made = fundraising.run_recurring()
		mine = [m for m in made if frappe.db.get_value("NGO Donation", m, "recurring_donation") == rec.name]
		self.assertEqual(len(mine), 2)
		self.assertGreater(
			getdate(frappe.db.get_value("NGO Recurring Donation", rec.name, "next_date")), getdate(nowdate())
		)

	def test_annual_statement(self):
		d = donor("_NC Statement")
		give(d, 25)
		give(d, 75)
		name = fundraising.build_statement(d, nowdate())
		statement = frappe.get_doc("NGO Gift Statement", name)
		self.assertEqual(statement.total_amount, 100)
		self.assertEqual(len(statement.lines), 2)


class TestGrants(NGOTestCase):
	def make_grant(self):
		if not frappe.db.exists("NGO Funder", "_NC Funder"):
			frappe.get_doc({"doctype": "NGO Funder", "funder_name": "_NC Funder"}).insert()
		start = getdate(nowdate()).replace(month=1, day=1)
		return frappe.get_doc(
			{
				"doctype": "NGO Grant",
				"title": "_NC Wells",
				"funder": "_NC Funder",
				"status": "Active",
				"amount_awarded": 10000,
				"start_date": start,
				"end_date": start.replace(month=12, day=31),
				"indirect_rate": 10,
				"allowed_variance": 10,
				"report_frequency": "Quarterly",
				"budget": [
					{"category": "Personnel", "budget_amount": 6000},
					{"category": "Travel", "budget_amount": 1000},
					{"category": "Indirect", "budget_amount": 700},
				],
				"tranches": [{"due_date": start, "amount": 5000}],
			}
		).insert()

	def test_award_makes_fund_and_reports(self):
		g = self.make_grant()
		self.assertTrue(g.fund)
		self.assertEqual(frappe.db.count("NGO Grant Report", {"grant": g.name}), 4)
		g.receive_tranche(g.tranches[0].name)
		self.assertEqual(frappe.db.get_value("NGO Fund", g.fund, "income_total"), 5000)

	def test_indirect_limit(self):
		g = self.make_grant()
		g.budget[2].budget_amount = 900
		with self.assertRaises(frappe.ValidationError):
			g.save()

	def test_expenses_respect_the_variance(self):
		g = self.make_grant()
		day = getdate(g.start_date)
		frappe.get_doc(
			{
				"doctype": "NGO Grant Expense",
				"grant": g.name,
				"category": "Travel",
				"expense_date": day,
				"amount": 1050,
				"description": "Trips",
			}
		).insert().submit()
		over = frappe.get_doc(
			{
				"doctype": "NGO Grant Expense",
				"grant": g.name,
				"category": "Travel",
				"expense_date": day,
				"amount": 100,
				"description": "More",
			}
		)
		with self.assertRaises(frappe.ValidationError):
			over.insert()
		g.reload()
		self.assertEqual(g.spent_to_date, 1050)
		line = next(line for line in g.budget if line.category == "Travel")
		self.assertEqual(line.line_status, "Over Budget (Allowed)")
		missing = frappe.get_doc(
			{
				"doctype": "NGO Grant Expense",
				"grant": g.name,
				"category": "Equipment",
				"expense_date": day,
				"amount": 10,
				"description": "x",
			}
		)
		with self.assertRaises(frappe.ValidationError):
			missing.insert()


class TestPrograms(NGOTestCase):
	def test_consent_and_indicator(self):
		if not frappe.db.exists("NGO Program", "_NC Program"):
			frappe.get_doc({"doctype": "NGO Program", "program_name": "_NC Program"}).insert()
		if not frappe.db.exists("NGO Project", "_NC Project"):
			frappe.get_doc(
				{"doctype": "NGO Project", "project_name": "_NC Project", "program": "_NC Program"}
			).insert()
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc(
				{
					"doctype": "NGO Beneficiary",
					"full_name": "No Consent",
					"project": "_NC Project",
					"consent_given": 0,
				}
			).insert()
		frappe.get_doc(
			{
				"doctype": "NGO Beneficiary",
				"full_name": "Asha",
				"project": "_NC Project",
				"consent_given": 1,
				"consent_date": nowdate(),
			}
		).insert()
		ind = frappe.get_doc(
			{
				"doctype": "NGO Indicator",
				"indicator_name": "Enrolled",
				"project": "_NC Project",
				"target": 4,
				"source": "Beneficiaries Enrolled",
			}
		).insert()
		program_ops.calculate(ind)
		ind.save()
		self.assertGreaterEqual(ind.latest_value, 1)
		self.assertTrue(ind.progress)
		self.assertGreaterEqual(frappe.db.get_value("NGO Project", "_NC Project", "active_beneficiaries"), 1)


class TestVolunteers(NGOTestCase):
	def volunteer(self, name, **kw):
		email = f"{name.lower()}@vol.test.example.com"
		existing = frappe.db.get_value("NGO Volunteer", {"email": email})
		if existing:
			return existing
		return (
			frappe.get_doc(
				dict(
					{"doctype": "NGO Volunteer", "volunteer_name": name, "email": email, "status": "Active"},
					**kw,
				)
			)
			.insert()
			.name
		)

	def shift(self, day, start="09:00:00", end="12:00:00", **kw):
		return frappe.get_doc(
			dict(
				{
					"doctype": "NGO Shift",
					"title": "Pack",
					"shift_date": day,
					"start_time": start,
					"end_time": end,
					"volunteers_needed": 2,
				},
				**kw,
			)
		).insert()

	def test_double_booking_and_checks(self):
		v = self.volunteer("Dana")
		day = add_days(nowdate(), 5)
		one = self.shift(day)
		volunteer_ops.sign_up(one.name, v)
		two = self.shift(day, "11:00:00", "14:00:00")
		with self.assertRaises(frappe.ValidationError):
			volunteer_ops.sign_up(two.name, v)
		checked = self.shift(add_days(nowdate(), 6), requires_check=1)
		with self.assertRaises(frappe.ValidationError):
			volunteer_ops.sign_up(checked.name, v)

	def test_completion_makes_hours(self):
		v = self.volunteer("Eli")
		s = self.shift(add_days(nowdate(), -1))
		volunteer_ops.sign_up(s.name, v)
		s.reload()
		with self.assertRaises(frappe.ValidationError):
			s.complete()
		s.signups[0].status = "Attended"
		s.save()
		made = s.complete()
		self.assertEqual(len(made), 1)
		self.assertEqual(frappe.db.get_value("NGO Volunteer Hours", made[0], "hours"), 3)
		self.assertGreaterEqual(frappe.db.get_value("NGO Volunteer", v, "total_hours"), 3)

	def test_application_form(self):
		r = portal.apply(
			{"name": "Fern Lee", "email": "fern@vol.test.example.com", "days": ["sat"], "skills": ["Driving"]}
		)
		self.assertTrue(r["ok"])
		doc = frappe.get_doc("NGO Volunteer", {"email": "fern@vol.test.example.com"})
		self.assertEqual(doc.status, "Applicant")
		self.assertTrue(doc.avail_sat)


class TestDonationPage(NGOTestCase):
	def test_pledge_without_gateway(self):
		frappe.db.set_single_value("NGO Connect Settings", "payment_gateway", None)
		clear_cache()
		r = payments.donate(
			{"amount": 30, "name": "Web Giver", "email": "web.giver@test.example.com", "email_optin": 1}
		)
		self.assertTrue(r["ok"])
		gift = frappe.get_doc("NGO Donation", r["reference"])
		self.assertEqual((gift.status, gift.source, gift.docstatus), ("Pending Payment", "Donation Page", 0))
		self.assertTrue(frappe.db.get_value("NGO Donor", gift.donor, "email_optin"))
		self.assertFalse(payments.donate({"amount": 0, "name": "x", "email": "x@y.com"})["ok"])

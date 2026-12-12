"""Pure tests for donor analytics, schedules, grants, indicators, volunteer matching and de-duplication.

Run with: bench --site <site> run-tests --app ngo_connect --module ngo_connect.tests.test_calculations
"""

import unittest
from datetime import date, datetime, timedelta

from ngo_connect.utils import dedupe, donors, grants, programs, schedules, volunteers


class TestRFM(unittest.TestCase):
	def test_quintiles(self):
		self.assertEqual(donors.quintile_scores([10, 20, 30, 40, 50]), [1, 2, 3, 4, 5])
		self.assertEqual(
			donors.quintile_scores([10, 20, 30, 40, 50], higher_is_better=False), [5, 4, 3, 2, 1]
		)
		self.assertEqual(donors.quintile_scores([7, 7, 7]), [1, 1, 1])
		self.assertEqual(donors.quintile_scores([]), [])

	def test_scores_and_segments(self):
		today = date(2026, 12, 12)
		rows = donors.rfm(
			[
				{"name": "big", "last_gift_date": date(2026, 12, 1), "gift_count": 20, "total": 9000},
				{"name": "gone", "last_gift_date": date(2021, 1, 1), "gift_count": 1, "total": 10},
				{"name": "mid", "last_gift_date": date(2026, 6, 1), "gift_count": 4, "total": 400},
				{"name": "lost_big", "last_gift_date": date(2022, 1, 1), "gift_count": 15, "total": 8000},
				{"name": "new", "last_gift_date": date(2026, 11, 30), "gift_count": 1, "total": 50},
				{"name": "never", "last_gift_date": None},
			],
			today,
		)
		by = {r["name"]: r for r in rows}
		self.assertNotIn("never", by)
		self.assertEqual(by["big"]["segment"], "Champions")
		self.assertEqual(by["gone"]["segment"], "Lost")
		self.assertEqual(by["lost_big"]["segment"], "Cannot Lose")
		self.assertEqual(by["new"]["segment"], "New")
		self.assertEqual(len(by["big"]["score"]), 3)

	def test_segment_rules(self):
		self.assertEqual(donors.segment(2, 3, 2), "At Risk")
		self.assertEqual(donors.segment(3, 4, 2), "Loyal")
		self.assertEqual(donors.segment(4, 2, 2), "Potential Loyal")
		self.assertEqual(donors.segment(2, 1, 1), "Hibernating")


class TestGivingStatus(unittest.TestCase):
	def test_lybunt_sybunt(self):
		self.assertEqual(donors.giving_status({2026}, 2026), "Current")
		self.assertEqual(donors.giving_status({2024, 2025}, 2026), "LYBUNT")
		self.assertEqual(donors.giving_status({2022}, 2026), "SYBUNT")
		self.assertEqual(donors.giving_status(set(), 2026), "Never")

	def test_retention(self):
		years = {"a": {2025, 2026}, "b": {2025}, "c": {2026}, "d": {2023, 2026}, "e": {2024}}
		r = donors.retention(years, 2026)
		self.assertEqual(
			(r["last_year"], r["this_year"], r["retained"], r["new"], r["reactivated"], r["lapsed"]),
			(2, 3, 1, 1, 1, 1),
		)
		self.assertEqual(r["retention_rate"], 50.0)
		self.assertIsNone(donors.retention({}, 2026)["retention_rate"])

	def test_status_ranges_movement(self):
		today = date(2026, 12, 12)
		self.assertEqual(donors.donor_status(None, today), "Prospect")
		self.assertEqual(donors.donor_status(date(2026, 1, 1), today), "Active")
		self.assertEqual(donors.donor_status(date(2025, 6, 12), today), "Lapsed")
		self.assertEqual(donors.donor_status(date(2025, 6, 13), today), "Active")
		self.assertEqual(donors.gift_range(99.99), "Under 100")
		self.assertEqual(donors.gift_range(1000), "1,000 - 4,999")
		self.assertEqual(donors.gift_range(30000), "25,000 and over")
		self.assertEqual(donors.movement(200, 100), "Upgraded")
		self.assertEqual(donors.movement(50, 100), "Downgraded")
		self.assertEqual(donors.movement(0, 100), "Lapsed")
		self.assertEqual(donors.movement(10, 0), "New or Reactivated")
		self.assertEqual(donors.summary([10, 30])["average"], 20)


class TestSchedules(unittest.TestCase):
	def test_add_months_keeps_anchor(self):
		jan31 = date(2026, 1, 31)
		self.assertEqual(schedules.add_months(jan31, 1), date(2026, 2, 28))
		self.assertEqual(schedules.add_months(date(2026, 2, 28), 1, anchor_day=31), date(2026, 3, 31))
		self.assertEqual(schedules.add_months(date(2026, 11, 15), 3), date(2027, 2, 15))

	def test_split_and_schedule(self):
		self.assertEqual(schedules.split_amount(100, 3), [33.33, 33.33, 33.34])
		self.assertAlmostEqual(sum(schedules.split_amount(1000, 7)), 1000, places=6)
		with self.assertRaises(ValueError):
			schedules.split_amount(10, 0)
		plan = schedules.pledge_schedule(1200, 4, "Quarterly", date(2026, 1, 31))
		self.assertEqual(
			[d for d, _a in plan],
			[date(2026, 1, 31), date(2026, 4, 30), date(2026, 7, 31), date(2026, 10, 31)],
		)
		self.assertEqual(
			schedules.pledge_schedule(500, 1, "Monthly", date(2026, 3, 1)), [(date(2026, 3, 1), 500)]
		)

	def test_allocation_oldest_first(self):
		rows = [
			{"due_date": date(2026, 2, 1), "amount": 100, "paid": 0},
			{"due_date": date(2026, 1, 1), "amount": 100, "paid": 40},
		]
		out, left = schedules.allocate(rows, 150)
		by = {r["due_date"]: r["paid"] for r in out}
		self.assertEqual(by[date(2026, 1, 1)], 100)
		self.assertEqual(by[date(2026, 2, 1)], 90)
		self.assertEqual(left, 0)
		_out, left = schedules.allocate(rows, 500)
		self.assertEqual(left, 340)

	def test_instalment_status(self):
		today = date(2026, 6, 1)
		self.assertEqual(schedules.instalment_status(100, 100, date(2026, 1, 1), today), "Paid")
		self.assertEqual(schedules.instalment_status(100, 0, date(2026, 1, 1), today), "Overdue")
		self.assertEqual(schedules.instalment_status(100, 20, date(2026, 1, 1), today), "Partly Paid")
		self.assertEqual(schedules.instalment_status(100, 0, date(2026, 9, 1), today), "Due")

	def test_recurring_dates(self):
		start = date(2026, 1, 31)
		self.assertEqual(schedules.next_recurring("Monthly", start, date(2026, 2, 1)), date(2026, 2, 28))
		self.assertEqual(schedules.next_recurring("Monthly", start, date(2026, 3, 1)), date(2026, 3, 31))
		self.assertEqual(
			schedules.next_recurring("Monthly", date(2026, 1, 10), date(2026, 1, 1), day_of_month=5),
			date(2026, 2, 5),
		)
		self.assertEqual(
			schedules.next_recurring("Yearly", date(2024, 2, 29), date(2025, 1, 1)), date(2025, 2, 28)
		)

	def test_fiscal_year_receipts_matching(self):
		self.assertEqual(
			schedules.fiscal_year(date(2026, 3, 31), 4), (date(2025, 4, 1), date(2026, 3, 31), "2025-26")
		)
		self.assertEqual(
			schedules.fiscal_year(date(2026, 7, 1), 1), (date(2026, 1, 1), date(2026, 12, 31), "2026")
		)
		self.assertEqual(schedules.deductible(100, 30), 70)
		self.assertEqual(schedules.deductible(100, 130), 0)
		self.assertEqual(schedules.matching_amount(100, 1), 100)
		self.assertEqual(schedules.matching_amount(1000, 2, used_this_year=4000, annual_cap=5000), 1000)
		self.assertEqual(schedules.matching_amount(1000, 1, used_this_year=5000, annual_cap=5000), 0)


class TestGrants(unittest.TestCase):
	def test_line_status_and_charging(self):
		self.assertEqual(grants.line_status(1000, 900)["status"], "Within Budget")
		self.assertEqual(grants.line_status(1000, 1080)["status"], "Over Budget (Allowed)")
		s = grants.line_status(1000, 1200)
		self.assertEqual(
			(s["status"], s["variance"], s["variance_pct"]), ("Over Allowed Variance", 200, 20.0)
		)
		self.assertEqual(grants.line_status(0, 50)["status"], "Over Allowed Variance")
		self.assertTrue(grants.can_charge(1000, 1000, 100))
		self.assertFalse(grants.can_charge(1000, 1000, 101))

	def test_pace(self):
		start, end = date(2026, 1, 1), date(2026, 12, 31)
		self.assertEqual(grants.elapsed_pct(start, end, date(2025, 6, 1)), 0)
		self.assertEqual(grants.elapsed_pct(start, end, date(2027, 6, 1)), 100)
		mid = date(2026, 7, 2)
		self.assertEqual(grants.pace(500, 1000, start, end, mid)["status"], "On Track")
		self.assertEqual(grants.pace(900, 1000, start, end, mid)["status"], "Overspending")
		self.assertEqual(grants.pace(100, 1000, start, end, mid)["status"], "Underspending")

	def test_indirect(self):
		lines = [
			{"category": "Personnel", "amount": 8000},
			{"category": "Travel", "amount": 2000},
			{"category": "Indirect", "amount": 1200},
		]
		self.assertEqual(grants.indirect_check(lines, 10), (1200, 1000, False))
		self.assertTrue(grants.indirect_check(lines, 15)[2])
		self.assertTrue(grants.indirect_check(lines, 0)[2])

	def test_report_schedule(self):
		reports = grants.report_schedule(date(2026, 1, 1), date(2026, 12, 31), "Quarterly")
		self.assertEqual([r["report_type"] for r in reports], ["Interim", "Interim", "Interim", "Final"])
		self.assertEqual(reports[0]["period_to"], date(2026, 3, 31))
		self.assertEqual(reports[0]["due_date"], date(2026, 4, 30))
		self.assertEqual(reports[-1]["due_date"], date(2027, 3, 1))
		self.assertEqual(len(grants.report_schedule(date(2026, 1, 1), date(2026, 12, 31), "Final Only")), 1)

	def test_fund_and_tranches(self):
		self.assertEqual(grants.fund_balance(100, 500, 200, 50, 10), 360)
		today = date(2026, 6, 1)
		self.assertEqual(grants.tranche_status(False, date(2026, 5, 1), today), "Overdue")
		self.assertEqual(grants.tranche_status(False, date(2026, 7, 1), today, requested=True), "Requested")
		self.assertEqual(grants.tranche_status(True, date(2026, 5, 1), today), "Received")


class TestIndicators(unittest.TestCase):
	def test_progress_both_directions(self):
		self.assertEqual(programs.progress(0, 200, 150), 75.0)
		self.assertEqual(programs.progress(40, 10, 25), 50.0)  # lower is better
		self.assertIsNone(programs.progress(0, 100, None))
		self.assertEqual(programs.progress(5, 5, 5), 100.0)

	def test_rag_and_age(self):
		self.assertEqual(programs.rag(55, 60), "Green")
		self.assertEqual(programs.rag(40, 60), "Amber")
		self.assertEqual(programs.rag(20, 60), "Red")
		self.assertEqual(programs.rag(95), "Green")
		self.assertEqual(programs.rag(None), "")
		self.assertEqual(programs.age(date(2000, 12, 13), date(2026, 12, 12)), 25)
		self.assertEqual(programs.age_band(12), "5-17")
		self.assertEqual(programs.age_band(None), "Unknown")


class TestVolunteers(unittest.TestCase):
	def test_times_and_hours(self):
		self.assertEqual(volunteers.as_time(timedelta(hours=9, minutes=30)).strftime("%H:%M"), "09:30")
		self.assertEqual(volunteers.as_time("17:45:00").hour, 17)
		self.assertEqual(volunteers.shift_hours(date(2026, 1, 1), "09:00:00", "13:30:00"), 4.5)
		self.assertEqual(volunteers.shift_hours(date(2026, 1, 1), "22:00:00", "02:00:00"), 4)
		a = volunteers.span(date(2026, 1, 1), "09:00", "12:00")
		self.assertTrue(volunteers.overlaps(a, volunteers.span(date(2026, 1, 1), "11:00", "13:00")))
		self.assertFalse(volunteers.overlaps(a, volunteers.span(date(2026, 1, 1), "12:00", "13:00")))
		self.assertEqual(volunteers.time_slot("18:00:00"), "Evenings")

	def test_matching(self):
		shift = {
			"date": date(2026, 12, 14),
			"start": "09:00",
			"end": "12:00",
			"skills": {"First Aid", "Driving"},
			"requires_check": True,
		}
		good = {
			"skills": {"First Aid", "Driving"},
			"days": {"mon"},
			"time_pref": "Mornings",
			"check_status": "Cleared",
			"check_expires": date(2027, 1, 1),
		}
		self.assertEqual(volunteers.match(good, shift)["score"], 100)
		half = dict(good, skills={"Driving"}, days={"sat"}, time_pref="Evenings")
		self.assertEqual(volunteers.match(half, shift)["score"], 25)
		expired = dict(good, check_expires=date(2026, 1, 1))
		self.assertFalse(volunteers.match(expired, shift)["eligible"])
		busy = dict(good, busy=[(datetime(2026, 12, 14, 11), datetime(2026, 12, 14, 14))])
		self.assertFalse(volunteers.match(busy, shift)["eligible"])

	def test_checks_fill_value(self):
		self.assertEqual(volunteers.check_expiry(date(2026, 1, 31), 12), date(2027, 1, 31))
		self.assertIsNone(volunteers.check_expiry(None, 12))
		self.assertTrue(volunteers.check_valid("Cleared", None, date(2026, 1, 1)))
		self.assertFalse(volunteers.check_valid("Pending", None, date(2026, 1, 1)))
		self.assertEqual(volunteers.fill_status(3, 3), "Full")
		self.assertEqual(volunteers.fill_status(3, 2), "Open")
		self.assertEqual(volunteers.hours_value(7.5, 30), 225)


class TestDedupe(unittest.TestCase):
	def test_normalising(self):
		self.assertEqual(dedupe.norm_email(" Ana@Example.COM "), "ana@example.com")
		self.assertEqual(dedupe.norm_phone("+44 (0)7700 900123"), dedupe.norm_phone("07700900123"))
		self.assertEqual(dedupe.norm_phone("123"), "")
		self.assertEqual(dedupe.norm_name("Dr. Smith, Jane"), dedupe.norm_name("Jane Smith"))

	def test_scores(self):
		self.assertEqual(dedupe.score({"email": "a@x.com"}, {"email": "A@x.com "})[0], 100)
		self.assertEqual(dedupe.score({"phone": "+1 555 010 9999"}, {"phone": "5550109999"})[0], 90)
		s, why = dedupe.score(
			{"name": "Jon Smith", "postal_code": "AB1 2CD"}, {"name": "John Smith", "postal_code": "ab12cd"}
		)
		self.assertGreaterEqual(s, 85)
		self.assertIn("postal", why)
		found = dedupe.candidates(
			{"id": 1, "name": "Jane Doe"},
			[{"id": 1, "name": "Jane Doe"}, {"id": 2, "name": "Jane Doe"}, {"id": 3, "name": "Bob Ray"}],
		)
		self.assertEqual([f["id"] for f in found], [2])


if __name__ == "__main__":
	unittest.main()

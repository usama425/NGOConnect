frappe.pages["ngo-dashboard"].on_page_load = (wrapper) => {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("NGO Dashboard"), single_column: true });
	wrapper.board = new ngo_connect.Dashboard(page);
	page.set_primary_action(__("Refresh"), () => wrapper.board.load(), "refresh");
	page.add_inner_button(__("New Donation"), () => frappe.new_doc("NGO Donation"));
	page.add_inner_button(__("Shift Board"), () => frappe.set_route("ngo-shift-board"));
};

frappe.pages["ngo-dashboard"].on_page_show = (wrapper) => wrapper.board && wrapper.board.load();

ngo_connect.Dashboard = class Dashboard {
	constructor(page) {
		this.page = page;
		this.$root = $("<div></div>").appendTo(page.main);
	}

	load() {
		ngo_connect.call("dashboard").then((d) => this.render(d));
	}

	render(d) {
		const k = d.kpis;
		const L = d.lists;
		const money = (v) => ngo_connect.money(v, k.currency);
		const kpi = ngo_connect.kpi;
		const e = ngo_connect.e;
		const report = (name) => `${ngo_connect.desk}/query-report/${encodeURIComponent(name)}`;
		const change = k.raised_last_year_to_date ? Math.round((100 * (k.raised - k.raised_last_year_to_date)) / k.raised_last_year_to_date) : null;
		const bar = (pct, color) => `<div class="nc-progress ${color || ""}"><div style="width:${Math.min(100, flt(pct))}%"></div></div>`;
		this.$root.html(`
			<div class="nc-kpis">
				${kpi(__("Raised in {0}", [k.fiscal_year]), money(k.raised), "green", ngo_connect.url("NGO Donation"))}
				${kpi(__("vs Last Year to Date"), change == null ? "—" : `${change > 0 ? "+" : ""}${change}%`, change == null ? "" : change >= 0 ? "green" : "red")}
				${kpi(__("Donors this Year"), k.donors, "blue", ngo_connect.url("NGO Donor"))}
				${kpi(__("Donor Retention"), k.retention_rate == null ? "—" : `${flt(k.retention_rate, 1)}%`, k.retention_rate != null && k.retention_rate < 45 ? "orange" : "green", report("NGO Donor Retention"))}
				${kpi(__("New Donors"), k.new_donors, "blue")}
				${kpi(__("LYBUNT Donors"), k.lybunt, k.lybunt ? "orange" : "", report("NGO LYBUNT and SYBUNT"))}
				${kpi(__("Open Pledges"), money(k.open_pledges), "", ngo_connect.url("NGO Pledge") + "?status=Open")}
				${kpi(__("Recurring per Month"), money(k.recurring_monthly), "green", ngo_connect.url("NGO Recurring Donation") + "?status=Active")}
				${kpi(__("Gifts to Confirm"), k.pending_gifts, k.pending_gifts ? "orange" : "", ngo_connect.url("NGO Donation") + "?docstatus=0")}
				${kpi(__("Active Grants"), k.active_grants, "blue", ngo_connect.url("NGO Grant"))}
				${kpi(__("Grant Reports Due (30 days)"), k.reports_due, k.reports_due ? "orange" : "green", report("NGO Grant Reporting Calendar"))}
				${kpi(__("Active Beneficiaries"), k.beneficiaries, "", ngo_connect.url("NGO Beneficiary"))}
				${kpi(__("Active Volunteers"), k.volunteers, "", ngo_connect.url("NGO Volunteer"))}
				${kpi(__("Applicants"), k.applicants, k.applicants ? "orange" : "", ngo_connect.url("NGO Volunteer") + "?status=Applicant")}
				${kpi(__("Volunteer Hours this Year"), flt(k.volunteer_hours, 1), "green", report("NGO Volunteer Hours Summary"))}
				${kpi(__("Open Shifts"), k.open_shifts, k.open_shifts ? "orange" : "", "#ngo-shift-board")}
			</div>
			<div class="nc-grid-2">
				<div class="nc-panel"><h5>${__("Gifts by month")}</h5><div class="nc-months"></div></div>
				<div class="nc-panel"><h5>${__("Donors by RFM segment")}</h5><div class="nc-segments"></div></div>
			</div>
			<div class="nc-grid-2">
				<div class="nc-panel"><h5>${__("Campaigns")}</h5>${ngo_connect.table(
					[
						{ label: __("Campaign"), html: (r) => ngo_connect.link("NGO Campaign", r.name) },
						{ label: __("Raised"), num: 1, html: (r) => money(r.raised) },
						{ label: __("Goal"), html: (r) => (r.goal ? bar(r.progress, r.progress >= 100 ? "green" : "") : "—") },
						{ label: __("Donors"), num: 1, field: "donor_count" },
					],
					L.campaigns,
					__("No active campaigns.")
				)}</div>
				<div class="nc-panel"><h5>${__("Fund balances")}</h5>${ngo_connect.table(
					[
						{ label: __("Fund"), html: (r) => ngo_connect.link("NGO Fund", r.name) },
						{ label: __("Type"), html: (r) => e(__(r.fund_type)) },
						{ label: __("Balance"), num: 1, html: (r) => money(r.balance) },
					],
					L.funds,
					__("No funds.")
				)}</div>
			</div>
			<div class="nc-grid-2">
				<div class="nc-panel"><h5>${__("Grants")}</h5>${ngo_connect.table(
					[
						{ label: __("Grant"), html: (r) => ngo_connect.link("NGO Grant", r.name, r.title) },
						{ label: __("Spent / Time"), html: (r) => `${flt(r.spend_rate, 0)}% / ${flt(r.time_elapsed, 0)}%` },
						{ label: __("Pace"), html: (r) => (r.spending_status ? ngo_connect.pill(r.spending_status) : "") },
						{ label: __("Next Report"), html: (r) => (r.next_report_due ? e(frappe.datetime.str_to_user(r.next_report_due)) : "—") },
					],
					L.grants,
					__("No active grants.")
				)}</div>
				<div class="nc-panel"><h5>${__("Top donors this year")}</h5>${ngo_connect.table(
					[
						{ label: __("Donor"), html: (r) => ngo_connect.link("NGO Donor", r.name, r.donor_name) },
						{ label: __("Segment"), html: (r) => (r.segment ? ngo_connect.pill(r.segment) : "") },
						{ label: __("Given"), num: 1, html: (r) => money(r.given_this_year) },
					],
					L.top_donors,
					__("No gifts yet this year.")
				)}</div>
			</div>
			<div class="nc-panel"><h5>${__("Indicators behind target")}</h5>${ngo_connect.table(
				[
					{ label: __("Indicator"), html: (r) => ngo_connect.link("NGO Indicator", r.name, r.indicator_name) },
					{ label: __("Project"), html: (r) => ngo_connect.link("NGO Project", r.project) },
					{ label: __("Progress"), html: (r) => bar(r.progress, r.rag_status === "Red" ? "red" : "orange") },
					{ label: __("RAG"), html: (r) => ngo_connect.pill(r.rag_status) },
				],
				L.indicators,
				__("Every indicator is on track.")
			)}</div>`);
		if (d.months.length) {
			new frappe.Chart(this.$root.find(".nc-months")[0], {
				type: "bar",
				height: 220,
				data: { labels: d.months.map((m) => m.month), datasets: [{ name: __("Gifts"), values: d.months.map((m) => flt(m.amount)) }] },
				colors: ["#be185d"],
			});
		}
		if (L.segments.length) {
			new frappe.Chart(this.$root.find(".nc-segments")[0], {
				type: "donut",
				height: 220,
				data: { labels: L.segments.map((s) => __(s.segment)), datasets: [{ values: L.segments.map((s) => s.count) }] },
			});
		} else {
			this.$root.find(".nc-segments").html(`<div class="nc-empty">${__("Segments are worked out every night.")}</div>`);
		}
	}
};

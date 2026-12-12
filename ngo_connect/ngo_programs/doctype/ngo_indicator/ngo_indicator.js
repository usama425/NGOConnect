frappe.ui.form.on("NGO Indicator", {
	refresh(frm) {
		if (!frm.is_new() && frm.doc.source !== "Manual") {
			frm.add_custom_button(__("Calculate Now"), () => frm.call("calculate_now").then(() => frm.reload_doc()));
		}
		const rows = (frm.doc.results || []).slice().sort((a, b) => (a.period_end > b.period_end ? 1 : -1));
		if (rows.length > 1) {
			const wrap = $('<div style="margin-bottom:12px"></div>');
			frm.dashboard.add_section(wrap, __("Trend"));
			new frappe.Chart(wrap[0], {
				type: "line",
				height: 200,
				data: {
					labels: rows.map((r) => frappe.datetime.str_to_user(r.period_end)),
					datasets: [{ name: frm.doc.indicator_name, values: rows.map((r) => flt(r.value)) }],
					yMarkers: [{ label: __("Target"), value: flt(frm.doc.target) }],
				},
				colors: ["#be185d"],
			});
			frm.dashboard.show();
		}
	},
});

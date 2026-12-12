frappe.ui.form.on("NGO Connect Settings", {
	refresh(frm) {
		frm.add_custom_button(__("Load Demo Data"), () =>
			frappe.confirm(__("Create demo funds, campaigns, donors, two years of gifts, grants, projects and volunteers?"), () =>
				frappe.call({ method: "ngo_connect.api.load_demo", freeze: true, freeze_message: __("Creating demo data...") }).then((r) => frappe.msgprint(r.message))
			)
		);
		frm.add_custom_button(__("Run Nightly Jobs Now"), () =>
			frappe.call({ method: "ngo_connect.api.run_daily", freeze: true }).then(() => frappe.show_alert({ message: __("Done"), indicator: "green" }))
		);
		frm.add_custom_button(__("Annual Gift Statements"), () =>
			frappe.prompt(
				[
					{ fieldname: "fiscal_year_date", fieldtype: "Date", label: __("Any day in the fiscal year"), default: frappe.datetime.add_months(frappe.datetime.get_today(), -12), reqd: 1 },
					{ fieldname: "send", fieldtype: "Check", label: __("Email them now") },
				],
				(v) => frappe.call({ method: "ngo_connect.api.build_statements", args: v, freeze: true }).then((r) => frappe.msgprint(r.message)),
				__("Annual Gift Statements")
			)
		);
	},
});

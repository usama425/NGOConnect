frappe.ui.form.on("NGO Grant", {
	refresh(frm) {
		if (frm.is_new()) return;
		const live = ["Awarded", "Active"].includes(frm.doc.status);
		if (live) {
			frm.add_custom_button(__("Record Expense"), () => frappe.new_doc("NGO Grant Expense", { grant: frm.doc.name })).addClass("btn-primary");
			(frm.doc.tranches || [])
				.filter((t) => t.status !== "Received")
				.forEach((t) => {
					frm.add_custom_button(`${frappe.datetime.str_to_user(t.due_date)} · ${ngo_connect.money(t.amount, frm.doc.currency)}`, () =>
						frappe.prompt(
							[
								{ fieldname: "amount", fieldtype: "Currency", label: __("Amount Received"), default: t.amount, reqd: 1 },
								{ fieldname: "received_date", fieldtype: "Date", label: __("Received on"), default: frappe.datetime.get_today(), reqd: 1 },
							],
							(v) => frm.call("receive_tranche", { row: t.name, ...v }).then(() => frm.reload_doc()),
							__("Tranche Received")
						)
					, __("Tranche Received"));
				});
		}
		frm.add_custom_button(__("Reports"), () => frappe.set_route("List", "NGO Grant Report", { grant: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Expenses"), () => frappe.set_route("List", "NGO Grant Expense", { grant: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Budget vs Actual"), () => frappe.set_route("query-report", "NGO Grant Budget vs Actual", { grant: frm.doc.name }), __("View"));
		if (live && frm.doc.start_date) {
			frm.dashboard.set_headline(
				`${__("Spent")} <b>${flt(frm.doc.spend_rate, 1)}%</b> ${__("of the budget")} · ${__("time gone")} <b>${flt(frm.doc.time_elapsed, 1)}%</b> · ${ngo_connect.pill(frm.doc.spending_status || "")}${frm.doc.next_report_due ? " · " + __("next report due {0}", [frappe.datetime.str_to_user(frm.doc.next_report_due)]) : ""}`
			);
		}
	},
});

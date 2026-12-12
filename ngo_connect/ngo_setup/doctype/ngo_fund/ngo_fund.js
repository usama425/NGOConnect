frappe.ui.form.on("NGO Fund", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Recalculate"), () => frm.call("recalculate").then(() => frm.reload_doc()));
		frm.add_custom_button(__("Donations"), () => frappe.set_route("List", "NGO Donation", { fund: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Fund Balances"), () => frappe.set_route("query-report", "NGO Fund Balances"), __("View"));
		if (frm.doc.fund_type !== "Unrestricted") {
			frm.add_custom_button(__("Release Restriction"), () => frappe.new_doc("NGO Fund Release", { from_fund: frm.doc.name }));
		}
	},
});

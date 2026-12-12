frappe.ui.form.on("NGO Recurring Donation", {
	refresh(frm) {
		if (frm.is_new()) return;
		const set = (status, ask) => () =>
			ask
				? frappe.prompt({ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 }, (v) => frm.call("change_status", { status, reason: v.reason }).then(() => frm.reload_doc()))
				: frm.call("change_status", { status }).then(() => frm.reload_doc());
		if (frm.doc.status === "Active") {
			frm.add_custom_button(__("Pause"), set("Paused"), __("Actions"));
			frm.add_custom_button(__("Cancel"), set("Cancelled", true), __("Actions"));
			frm.add_custom_button(__("Make Due Gifts Now"), () => frm.call("make_due_gifts").then((r) => frappe.msgprint(__("{0} draft gift(s) made.", [(r.message || []).length]))), __("Actions"));
		} else if (frm.doc.status === "Paused") {
			frm.add_custom_button(__("Resume"), set("Active"), __("Actions"));
		}
		frm.add_custom_button(__("Gifts"), () => frappe.set_route("List", "NGO Donation", { recurring_donation: frm.doc.name }), __("View"));
	},
});

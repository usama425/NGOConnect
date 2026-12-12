frappe.ui.form.on("NGO Grant Expense", {
	setup(frm) {
		frm.set_query("grant", () => ({ filters: { status: ["in", ["Awarded", "Active"]] } }));
	},
	refresh(frm) {
		if (frm.doc.docstatus === 0 && !frm.is_new() && !frm.doc.variance_approved_by && frappe.user.has_role("NGO Manager")) {
			frm.add_custom_button(__("Approve Over-Budget Spending"), () => frm.call("approve_variance").then(() => frm.reload_doc()), __("Actions"));
		}
	},
});

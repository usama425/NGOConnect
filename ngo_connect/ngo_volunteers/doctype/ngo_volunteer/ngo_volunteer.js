frappe.ui.form.on("NGO Volunteer", {
	refresh(frm) {
		if (frm.is_new()) return;
		if (frm.doc.status === "Applicant") {
			frm.add_custom_button(__("Approve"), () => frm.call("approve").then(() => frm.reload_doc())).addClass("btn-primary");
			frm.add_custom_button(__("Reject"), () => frm.call("reject").then(() => frm.reload_doc()));
		}
		frm.add_custom_button(__("Hours"), () => frappe.set_route("List", "NGO Volunteer Hours", { volunteer: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Log Hours"), () => frappe.new_doc("NGO Volunteer Hours", { volunteer: frm.doc.name }), __("Create"));
		if (frm.doc.background_check === "Cleared" && frm.doc.check_expires && frm.doc.check_expires < frappe.datetime.get_today()) {
			frm.dashboard.add_comment(__("The background check expired on {0}.", [frappe.datetime.str_to_user(frm.doc.check_expires)]), "red", true);
		}
	},
});

frappe.ui.form.on("NGO Beneficiary", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Record Service"), () => frappe.new_doc("NGO Service Record", { beneficiary: frm.doc.name })).addClass("btn-primary");
		frm.add_custom_button(__("Services"), () => frappe.set_route("List", "NGO Service Record", { beneficiary: frm.doc.name }), __("View"));
	},
	consent_given(frm) {
		if (frm.doc.consent_given && !frm.doc.consent_date) frm.set_value("consent_date", frappe.datetime.get_today());
	},
});

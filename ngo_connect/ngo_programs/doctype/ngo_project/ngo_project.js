frappe.ui.form.on("NGO Project", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Recalculate Reach and Indicators"), () => frm.call("recalculate").then(() => frm.reload_doc()), __("Actions"));
		frm.add_custom_button(__("Beneficiaries"), () => frappe.set_route("List", "NGO Beneficiary", { project: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Indicators"), () => frappe.set_route("List", "NGO Indicator", { project: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Shifts"), () => frappe.set_route("List", "NGO Shift", { project: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Indicator"), () => frappe.new_doc("NGO Indicator", { project: frm.doc.name }), __("Create"));
		frm.add_custom_button(__("Beneficiary"), () => frappe.new_doc("NGO Beneficiary", { project: frm.doc.name, consent_given: 0 }), __("Create"));
		if (frm.doc.target_beneficiaries) {
			const pct = Math.min(100, (100 * (frm.doc.beneficiaries_served || 0)) / frm.doc.target_beneficiaries);
			frm.dashboard.set_headline(`${__("Reached {0} of {1} beneficiaries", [frm.doc.beneficiaries_served || 0, frm.doc.target_beneficiaries])}<div class="nc-progress" style="margin-top:6px"><div style="width:${pct}%"></div></div>`);
		}
	},
});

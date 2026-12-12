frappe.ui.form.on("NGO Campaign", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Recalculate"), () => frm.call("recalculate").then(() => frm.reload_doc()));
		frm.add_custom_button(__("Donations"), () => frappe.set_route("List", "NGO Donation", { campaign: frm.doc.name }), __("View"));
		frm.add_custom_button(__("New Donation"), () => frappe.new_doc("NGO Donation", { campaign: frm.doc.name }), __("Create"));
		if (frm.doc.goal) {
			const pct = Math.min(100, flt(frm.doc.progress));
			frm.dashboard.set_headline(
				`${__("Raised")} <b>${ngo_connect.money(frm.doc.raised, frm.doc.currency)}</b> ${__("of")} ${ngo_connect.money(frm.doc.goal, frm.doc.currency)}
				<div class="nc-progress ${pct >= 100 ? "green" : ""}" style="margin-top:6px"><div style="width:${pct}%"></div></div>`
			);
		}
	},
});

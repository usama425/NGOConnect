frappe.ui.form.on("NGO Pledge", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.status !== "Open") return;
		const next = (frm.doc.schedule || []).find((r) => r.status !== "Paid");
		frm.add_custom_button(__("Record Payment"), () =>
			frappe.new_doc("NGO Donation", {
				donor: frm.doc.donor,
				pledge: frm.doc.name,
				amount: next ? flt(next.amount) - flt(next.paid_amount) : frm.doc.outstanding_amount,
				campaign: frm.doc.campaign,
				fund: frm.doc.fund,
				currency: frm.doc.currency,
			})
		).addClass("btn-primary");
		frm.add_custom_button(__("Write Off the Rest"), () =>
			frappe.prompt({ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 }, (v) => frm.call("write_off", v).then(() => frm.reload_doc()))
		, __("Actions"));
		frm.add_custom_button(__("Cancel"), () =>
			frappe.prompt({ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 }, (v) => frm.call("cancel_pledge", v).then(() => frm.reload_doc()))
		, __("Actions"));
		const pct = frm.doc.total_amount ? Math.min(100, (100 * flt(frm.doc.fulfilled_amount)) / frm.doc.total_amount) : 0;
		frm.dashboard.set_headline(`${__("Paid")} ${ngo_connect.money(frm.doc.fulfilled_amount, frm.doc.currency)} ${__("of")} ${ngo_connect.money(frm.doc.total_amount, frm.doc.currency)}<div class="nc-progress" style="margin-top:6px"><div style="width:${pct}%"></div></div>`);
	},
});

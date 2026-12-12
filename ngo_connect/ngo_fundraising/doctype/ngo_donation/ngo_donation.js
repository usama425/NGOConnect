frappe.ui.form.on("NGO Donation", {
	setup(frm) {
		frm.set_query("pledge", () => ({ filters: { donor: frm.doc.donor, status: "Open" } }));
		frm.set_query("recurring_donation", () => ({ filters: { donor: frm.doc.donor } }));
		frm.set_query("campaign", () => ({ filters: { status: ["in", ["Active", "Planned"]] } }));
		frm.set_query("fund", () => ({ filters: { is_active: 1 } }));
		frm.set_query("fund", "allocations", () => ({ filters: { is_active: 1 } }));
	},
	refresh(frm) {
		if (frm.doc.docstatus === 1) {
			frm.add_custom_button(__("Refund"), () =>
				frappe.prompt(
					[
						{ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 },
						{ fieldname: "refund_date", fieldtype: "Date", label: __("Refund Date"), default: frappe.datetime.get_today() },
					],
					(v) => frm.call("refund", v).then(() => frm.reload_doc()),
					__("Refund Gift")
				)
			, __("Actions"));
			frm.add_custom_button(__("Email Receipt"), () => frm.call("send_receipt").then(() => frappe.show_alert({ message: __("Sent"), indicator: "green" })), __("Actions"));
			if (frm.doc.receipt_number) {
				frm.add_custom_button(__("Print Receipt"), () =>
					window.open(`/api/method/frappe.utils.print_format.download_pdf?doctype=${encodeURIComponent(frm.doctype)}&name=${encodeURIComponent(frm.doc.name)}&format=${encodeURIComponent("NGO Donation Receipt")}`)
				, __("Actions"));
			}
		}
		if (frm.doc.docstatus === 0 && frm.doc.donor && !frm.doc.pledge) {
			frappe.db.get_list("NGO Pledge", { filters: { donor: frm.doc.donor, status: "Open" }, fields: ["name", "outstanding_amount"], limit: 1 }).then((rows) => {
				if (rows.length) frm.dashboard.add_comment(__("{0} has an open pledge {1} with {2} outstanding.", [frm.doc.donor_name || frm.doc.donor, rows[0].name, ngo_connect.money(rows[0].outstanding_amount, frm.doc.currency)]), "blue", true);
			});
		}
	},
	campaign(frm) {
		if (frm.doc.campaign && !frm.doc.fund) frappe.db.get_value("NGO Campaign", frm.doc.campaign, "fund").then((r) => r.message && r.message.fund && frm.set_value("fund", r.message.fund));
	},
});

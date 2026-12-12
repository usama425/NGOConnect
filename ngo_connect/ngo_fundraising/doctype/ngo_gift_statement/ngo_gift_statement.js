frappe.ui.form.on("NGO Gift Statement", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.status === "Void") return;
		if (frm.doc.status !== "Sent") {
			frm.add_custom_button(__("Refresh Gifts"), () => frm.call("refresh_lines").then(() => frm.reload_doc()));
		}
		frm.add_custom_button(__("Email to Donor"), () => frm.call("send").then(() => frm.reload_doc())).addClass("btn-primary");
		frm.add_custom_button(__("Void"), () =>
			frappe.prompt({ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 }, (v) => frm.call("void", v).then(() => frm.reload_doc()))
		, __("Actions"));
	},
});

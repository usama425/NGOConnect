frappe.ui.form.on("NGO Grant Report", {
	refresh(frm) {
		if (frm.is_new()) return;
		const mark = (status, ask) => () =>
			ask
				? frappe.prompt({ fieldname: "feedback", fieldtype: "Small Text", label: __("Funder feedback") }, (v) => frm.call("mark", { status, feedback: v.feedback }).then(() => frm.reload_doc()))
				: frm.call("mark", { status }).then(() => frm.reload_doc());
		if (["Due", "In Progress", "Revision Requested"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Mark Submitted"), mark("Submitted")).addClass("btn-primary");
		}
		if (frm.doc.status === "Submitted") {
			frm.add_custom_button(__("Accepted by Funder"), mark("Accepted", true), __("Funder"));
			frm.add_custom_button(__("Revision Requested"), mark("Revision Requested", true), __("Funder"));
		}
		frm.add_custom_button(__("Financial Report"), () =>
			window.open(`/api/method/frappe.utils.print_format.download_pdf?doctype=${encodeURIComponent(frm.doctype)}&name=${encodeURIComponent(frm.doc.name)}&format=${encodeURIComponent("NGO Grant Financial Report")}`)
		, __("View"));
	},
});

frappe.ui.form.on("NGO Shift", {
	refresh(frm) {
		if (frm.is_new() || ["Completed", "Cancelled"].includes(frm.doc.status)) return;
		frm.add_custom_button(__("Suggest Volunteers"), () =>
			frm.call("suggest").then((r) => {
				const rows = r.message || [];
				if (!rows.length) return frappe.msgprint(__("No available volunteers match this shift."));
				const d = new frappe.ui.Dialog({ title: __("Best matches"), fields: [{ fieldtype: "HTML", fieldname: "list" }] });
				d.fields_dict.list.$wrapper.html(
					ngo_connect.table(
						[
							{ label: __("Volunteer"), html: (x) => ngo_connect.link("NGO Volunteer", x.volunteer, x.volunteer_name) },
							{ label: __("Score"), num: 1, field: "score" },
							{ label: __("Why"), html: (x) => ngo_connect.e(x.reasons.join(", ")) },
							{ label: "", html: (x) => `<button class="btn btn-xs btn-primary nc-add" data-v="${ngo_connect.e(x.volunteer)}">${__("Add")}</button>` },
						],
						rows
					)
				);
				d.fields_dict.list.$wrapper.find(".nc-add").on("click", function () {
					frm.call("add_volunteer", { volunteer: $(this).data("v") }).then(() => {
						$(this).prop("disabled", true).text(__("Added"));
						frm.reload_doc();
					});
				});
				d.show();
			})
		).addClass("btn-primary");
		frm.add_custom_button(__("Complete Shift"), () =>
			frm.call("complete").then((r) => {
				frappe.show_alert({ message: __("{0} hours entries made", [(r.message || []).length]), indicator: "green" });
				frm.reload_doc();
			})
		, __("Actions"));
		frm.add_custom_button(__("Cancel Shift"), () =>
			frappe.prompt({ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 }, (v) => frm.call("cancel_shift", v).then(() => frm.reload_doc()))
		, __("Actions"));
		frm.add_custom_button(__("Shift Board"), () => frappe.set_route("ngo-shift-board"), __("View"));
	},
});

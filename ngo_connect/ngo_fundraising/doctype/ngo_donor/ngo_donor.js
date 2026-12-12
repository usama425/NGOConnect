frappe.ui.form.on("NGO Donor", {
	setup(frm) {
		frm.set_query("employer", () => ({ filters: { donor_type: ["!=", "Individual"] } }));
	},
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("New Donation"), () => frappe.new_doc("NGO Donation", { donor: frm.doc.name })).addClass("btn-primary");
		frm.add_custom_button(__("Pledge"), () => frappe.new_doc("NGO Pledge", { donor: frm.doc.name }), __("Create"));
		frm.add_custom_button(__("Recurring Gift"), () => frappe.new_doc("NGO Recurring Donation", { donor: frm.doc.name }), __("Create"));
		frm.add_custom_button(__("Log Interaction"), () => frappe.new_doc("NGO Interaction", { donor: frm.doc.name }), __("Create"));
		frm.add_custom_button(__("Donations"), () => frappe.set_route("List", "NGO Donation", { donor: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Interactions"), () => frappe.set_route("List", "NGO Interaction", { donor: frm.doc.name }), __("View"));
		if (frm.doc.email && !frm.doc.user) {
			frm.add_custom_button(__("Invite to Donor Portal"), () =>
				frappe.call({ method: "ngo_connect.api.invite_donor", args: { donor: frm.doc.name } }).then(() => frm.reload_doc())
			, __("Actions"));
		}
		frm.add_custom_button(__("Recalculate Giving"), () => frm.call("recalculate").then(() => frm.reload_doc()), __("Actions"));
		frm.add_custom_button(__("Find Duplicates"), () =>
			frm.call("find_duplicates").then((r) => {
				const rows = r.message || [];
				if (!rows.length) return frappe.msgprint(__("No likely duplicates."));
				const e = ngo_connect.e;
				const d = new frappe.ui.Dialog({
					title: __("Possible duplicates"),
					fields: [{ fieldtype: "HTML", fieldname: "list" }],
				});
				d.fields_dict.list.$wrapper.html(
					ngo_connect.table(
						[
							{ label: __("Donor"), html: (x) => ngo_connect.link("NGO Donor", x.id, x.name) },
							{ label: __("Email"), field: "email" },
							{ label: __("Score"), num: 1, field: "score" },
							{ label: __("Why"), field: "why" },
							{ label: "", html: (x) => `<button class="btn btn-xs btn-default nc-merge" data-id="${e(x.id)}">${__("Merge this donor into it")}</button>` },
						],
						rows
					)
				);
				d.fields_dict.list.$wrapper.find(".nc-merge").on("click", function () {
					const target = $(this).data("id");
					frappe.confirm(__("Move all gifts of {0} to {1} and delete {0}?", [frm.doc.name, target]), () =>
						frm.call("merge_into", { target }).then((res) => {
							d.hide();
							frappe.set_route("Form", "NGO Donor", res.message);
						})
					);
				});
				d.show();
			})
		, __("Actions"));
		if (frm.doc.total_given) {
			frm.dashboard.set_headline(
				`${__("Given")} <b>${ngo_connect.money(frm.doc.total_given, frm.doc.currency)}</b> · ${__("{0} gifts", [frm.doc.gift_count])}${frm.doc.segment ? " · " + ngo_connect.pill(frm.doc.segment) : ""}`
			);
		}
	},
});

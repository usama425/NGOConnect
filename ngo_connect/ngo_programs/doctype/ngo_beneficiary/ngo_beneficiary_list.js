frappe.listview_settings["NGO Beneficiary"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		return ngo_connect.indicator(doc.status);
	},
};

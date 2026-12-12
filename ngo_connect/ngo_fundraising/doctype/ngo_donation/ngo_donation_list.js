frappe.listview_settings["NGO Donation"] = {
	add_fields: ["status", "docstatus"],
	get_indicator(doc) {
		return ngo_connect.indicator(doc.status);
	},
};

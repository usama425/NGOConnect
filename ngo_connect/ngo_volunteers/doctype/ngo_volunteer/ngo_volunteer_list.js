frappe.listview_settings["NGO Volunteer"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		return ngo_connect.indicator(doc.status);
	},
};

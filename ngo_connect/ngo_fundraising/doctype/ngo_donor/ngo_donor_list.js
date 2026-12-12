frappe.listview_settings["NGO Donor"] = {
	add_fields: ["status", "segment"],
	get_indicator(doc) {
		return doc.status === "Do Not Contact" ? [__("Do Not Contact"), "red", "status,=,Do Not Contact"] : ngo_connect.indicator(doc.status);
	},
};

frappe.listview_settings["NGO Shift"] = {
	add_fields: ["status", "filled", "volunteers_needed"],
	get_indicator(doc) {
		if (doc.status === "Open" && !doc.filled) return [__("Nobody Yet"), "red", "status,=,Open"];
		return ngo_connect.indicator(doc.status);
	},
};

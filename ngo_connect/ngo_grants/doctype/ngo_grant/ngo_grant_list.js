frappe.listview_settings["NGO Grant"] = {
	add_fields: ["status", "spending_status"],
	get_indicator(doc) {
		if (doc.status === "Active" && doc.spending_status && doc.spending_status !== "On Track") return [__(doc.spending_status), ngo_connect.COLORS[doc.spending_status], `spending_status,=,${doc.spending_status}`];
		return ngo_connect.indicator(doc.status);
	},
};

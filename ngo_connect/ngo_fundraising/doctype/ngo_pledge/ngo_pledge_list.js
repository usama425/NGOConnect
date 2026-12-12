frappe.listview_settings["NGO Pledge"] = {
	add_fields: ["status", "next_due_date"],
	get_indicator(doc) {
		if (doc.status === "Open" && doc.next_due_date && doc.next_due_date < frappe.datetime.get_today()) return [__("Overdue"), "red", "status,=,Open"];
		return ngo_connect.indicator(doc.status);
	},
};

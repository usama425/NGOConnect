frappe.listview_settings["NGO Grant Report"] = {
	add_fields: ["status", "due_date"],
	get_indicator(doc) {
		if (["Due", "In Progress", "Revision Requested"].includes(doc.status) && doc.due_date < frappe.datetime.get_today()) return [__("Overdue"), "red", "status,in,Due,In Progress"];
		return ngo_connect.indicator(doc.status);
	},
};

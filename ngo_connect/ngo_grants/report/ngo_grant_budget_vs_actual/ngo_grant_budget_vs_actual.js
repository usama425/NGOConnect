frappe.query_reports["NGO Grant Budget vs Actual"] = {
	filters: [
		{ fieldname: "grant", label: __("Grant"), fieldtype: "Link", options: "NGO Grant" },
		{ fieldname: "to_date", label: __("Spent up to"), fieldtype: "Date", default: frappe.datetime.get_today() },
	],
};

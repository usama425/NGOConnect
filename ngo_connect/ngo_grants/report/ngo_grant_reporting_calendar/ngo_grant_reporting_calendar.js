frappe.query_reports["NGO Grant Reporting Calendar"] = {
	filters: [
		{ fieldname: "days", label: __("Due within (days)"), fieldtype: "Int", default: 90 },
		{ fieldname: "include_done", label: __("Include Submitted and Accepted"), fieldtype: "Check" },
	],
};

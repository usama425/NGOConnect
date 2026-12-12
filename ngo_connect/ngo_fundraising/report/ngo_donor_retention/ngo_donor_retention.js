frappe.query_reports["NGO Donor Retention"] = {
	filters: [
		{ fieldname: "years", label: __("Years"), fieldtype: "Int", default: 5 },
	],
};

frappe.query_reports["NGO Gift Range Analysis"] = {
	filters: [
		{ fieldname: "from_date", label: __("From"), fieldtype: "Date", default: frappe.datetime.year_start(), reqd: 1 },
		{ fieldname: "to_date", label: __("To"), fieldtype: "Date", default: frappe.datetime.get_today(), reqd: 1 },
		{ fieldname: "campaign", label: __("Campaign"), fieldtype: "Link", options: "NGO Campaign" },
		{ fieldname: "fund", label: __("Fund"), fieldtype: "Link", options: "NGO Fund" },
	],
};

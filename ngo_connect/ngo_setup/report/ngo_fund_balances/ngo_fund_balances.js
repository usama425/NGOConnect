frappe.query_reports["NGO Fund Balances"] = {
	filters: [
		{ fieldname: "fund_type", label: __("Fund Type"), fieldtype: "Select", options: "\nUnrestricted\nRestricted\nEndowment" },
		{ fieldname: "include_inactive", label: __("Include Inactive Funds"), fieldtype: "Check" },
	],
};

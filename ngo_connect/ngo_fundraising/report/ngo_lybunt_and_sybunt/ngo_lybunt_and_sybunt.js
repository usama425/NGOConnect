frappe.query_reports["NGO LYBUNT and SYBUNT"] = {
	filters: [
		{ fieldname: "show", label: __("Show"), fieldtype: "Select", options: "LYBUNT and SYBUNT\nLYBUNT\nSYBUNT", default: "LYBUNT and SYBUNT" },
		{ fieldname: "min_given", label: __("Gave at Least (lifetime)"), fieldtype: "Currency" },
	],
};

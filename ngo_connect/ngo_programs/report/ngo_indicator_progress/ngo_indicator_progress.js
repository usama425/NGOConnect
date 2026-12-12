frappe.query_reports["NGO Indicator Progress"] = {
	filters: [
		{ fieldname: "program", label: __("Program"), fieldtype: "Link", options: "NGO Program" },
		{ fieldname: "project", label: __("Project"), fieldtype: "Link", options: "NGO Project" },
		{ fieldname: "rag_status", label: __("RAG"), fieldtype: "Select", options: "\nGreen\nAmber\nRed" },
	],
};

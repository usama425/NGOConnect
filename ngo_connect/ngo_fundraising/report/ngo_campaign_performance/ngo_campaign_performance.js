frappe.query_reports["NGO Campaign Performance"] = {
	filters: [
		{ fieldname: "status", label: __("Status"), fieldtype: "Select", options: "\nPlanned\nActive\nCompleted\nCancelled" },
		{ fieldname: "campaign_type", label: __("Type"), fieldtype: "Select", options: "\nAppeal\nEvent\nOnline\nDirect Mail\nMajor Gifts\nPeer-to-Peer\nCorporate\nOther" },
	],
};

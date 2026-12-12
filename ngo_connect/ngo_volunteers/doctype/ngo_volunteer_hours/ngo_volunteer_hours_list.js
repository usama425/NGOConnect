frappe.listview_settings["NGO Volunteer Hours"] = {
	get_indicator(doc) {
		return doc.docstatus === 1 ? [__("Approved"), "green", "docstatus,=,1"] : doc.docstatus === 2 ? [__("Cancelled"), "gray", "docstatus,=,2"] : [__("Pending"), "orange", "docstatus,=,0"];
	},
};

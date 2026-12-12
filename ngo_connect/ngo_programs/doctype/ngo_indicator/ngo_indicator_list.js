frappe.listview_settings["NGO Indicator"] = {
	add_fields: ["rag_status"],
	get_indicator(doc) {
		return doc.rag_status ? [__(doc.rag_status), ngo_connect.COLORS[doc.rag_status], `rag_status,=,${doc.rag_status}`] : [__("No Data"), "gray"];
	},
};

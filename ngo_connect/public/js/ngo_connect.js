frappe.provide("ngo_connect");

// where the desk lives: /desk from Frappe v16, /app before
ngo_connect.desk = "/desk";

ngo_connect.COLORS = {
	Draft: "gray",
	Received: "green",
	Refunded: "red",
	Cancelled: "gray",
	Open: "orange",
	Fulfilled: "green",
	"Written Off": "red",
	Active: "green",
	Paused: "orange",
	Ended: "gray",
	Lapsed: "orange",
	Prospect: "blue",
	Issued: "blue",
	Sent: "green",
	Void: "red",
	Applied: "blue",
	Awarded: "purple",
	Closed: "gray",
	Declined: "red",
	Withdrawn: "gray",
	Due: "orange",
	"In Progress": "blue",
	Submitted: "purple",
	Accepted: "green",
	"Revision Requested": "red",
	Expected: "gray",
	Requested: "blue",
	"On Track": "green",
	Underspending: "yellow",
	Overspending: "red",
	Planned: "gray",
	Completed: "green",
	"On Hold": "orange",
	Exited: "gray",
	Graduated: "green",
	Applicant: "blue",
	Inactive: "gray",
	Rejected: "red",
	Full: "blue",
	"Signed Up": "blue",
	Confirmed: "green",
	Attended: "green",
	"No Show": "red",
	Pending: "orange",
	Approved: "green",
	Green: "green",
	Amber: "orange",
	Red: "red",
	Champions: "green",
	Loyal: "green",
	"Potential Loyal": "blue",
	New: "cyan",
	"At Risk": "orange",
	"Cannot Lose": "red",
	Hibernating: "gray",
	Lost: "gray",
	Cleared: "green",
	Expired: "red",
	Failed: "red",
};

ngo_connect.e = (value) => frappe.utils.escape_html(value == null ? "" : String(value));

ngo_connect.call = (method, args) => frappe.xcall(`ngo_connect.api.${method}`, args || {});

ngo_connect.num = (value, decimals = 3) => (value == null || value === "" ? "—" : format_number(value, null, decimals));

ngo_connect.pct = (value, decimals = 1) => (value == null ? "—" : `${flt(value, decimals)}%`);

ngo_connect.money = (value, currency) => format_currency(value || 0, currency || frappe.defaults.get_default("currency"));

ngo_connect.pill = (text, color) =>
	`<span class="indicator-pill ${color || ngo_connect.COLORS[text] || "gray"}">${ngo_connect.e(__(text))}</span>`;

ngo_connect.indicator = (status, field = "status") => [__(status), ngo_connect.COLORS[status] || "gray", `${field},=,${status}`];

ngo_connect.url = (doctype, name) => `${ngo_connect.desk}/${frappe.router.slug(doctype)}${name ? "/" + encodeURIComponent(name) : ""}`;

ngo_connect.link = (doctype, name, label) => `<a href="${ngo_connect.url(doctype, name)}">${ngo_connect.e(label || name)}</a>`;

ngo_connect.kpi = (label, value, color, href) => `
	<a class="nc-kpi ${color || ""}" ${href ? `href="${href}"` : ""}>
		<div class="nc-kpi-value">${value}</div>
		<div class="nc-kpi-label">${ngo_connect.e(label)}</div>
	</a>`;

ngo_connect.table = (columns, rows, empty) => {
	if (!rows.length) return `<div class="nc-empty">${ngo_connect.e(empty || __("Nothing here yet."))}</div>`;
	const head = columns.map((c) => `<th class="${c.num ? "num" : ""}">${ngo_connect.e(c.label)}</th>`).join("");
	const body = rows
		.map((r) => `<tr>${columns.map((c) => `<td class="${c.num ? "num" : ""}">${c.html ? c.html(r) : ngo_connect.e(r[c.field])}</td>`).join("")}</tr>`)
		.join("");
	return `<table class="nc-table"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
};

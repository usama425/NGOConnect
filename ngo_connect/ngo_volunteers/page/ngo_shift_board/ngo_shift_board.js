frappe.pages["ngo-shift-board"].on_page_load = (wrapper) => {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Shift Board"), single_column: true });
	wrapper.board = new ngo_connect.ShiftBoard(page);
};

frappe.pages["ngo-shift-board"].on_page_show = (wrapper) => wrapper.board && wrapper.board.load();

ngo_connect.ShiftBoard = class ShiftBoard {
	constructor(page) {
		this.page = page;
		this.start = frappe.datetime.get_today();
		page.set_primary_action(__("New Shift"), () => frappe.new_doc("NGO Shift", { shift_date: this.start }), "add");
		page.add_inner_button(__("Previous Week"), () => this.move(-7));
		page.add_inner_button(__("This Week"), () => ((this.start = frappe.datetime.get_today()), this.load()));
		page.add_inner_button(__("Next Week"), () => this.move(7));
		this.$root = $(`<div></div>`).appendTo(page.main);
	}

	move(days) {
		this.start = frappe.datetime.add_days(this.start, days);
		this.load();
	}

	load() {
		ngo_connect.call("shift_board", { start: this.start }).then((d) => this.render(d));
	}

	render(d) {
		const e = ngo_connect.e;
		this.start = d.start;
		const today = frappe.datetime.get_today();
		let html = `<p class="nc-muted">${__("Week of {0}", [frappe.datetime.str_to_user(d.start)])} · ${__("Click a volunteer to mark attendance; click a shift to open it.")}</p><div class="nc-board">`;
		for (let i = 0; i < 7; i++) {
			const day = frappe.datetime.add_days(d.start, i);
			const shifts = d.shifts.filter((s) => s.shift_date === day);
			html += `<div class="nc-day ${day === today ? "today" : ""}"><h6>${e(moment(day).format("ddd D MMM"))}</h6>`;
			shifts.forEach((s) => {
				const state = s.filled >= s.volunteers_needed ? "full" : s.filled ? "short" : "empty";
				const people = s.people
					.map((p) => `<a class="nc-person" data-shift="${e(s.name)}" data-v="${e(p.volunteer)}" data-status="${e(p.status)}">${e(p.volunteer_name || p.volunteer)}</a> ${ngo_connect.pill(p.status)}`)
					.join("<br>");
				html += `<div class="nc-shift ${state}" data-shift="${e(s.name)}">
					<div class="nc-shift-title">${e(s.title)}</div>
					<div>${e(s.start)}–${e(s.end)}${s.location ? " · " + e(s.location) : ""}</div>
					<div>${s.filled} / ${s.volunteers_needed} ${s.status === "Completed" ? ngo_connect.pill("Completed") : ""}</div>
					<div class="nc-people">${people}</div>
				</div>`;
			});
			html += `</div>`;
		}
		html += `</div>`;
		this.$root.html(html);
		this.$root.find(".nc-shift").on("click", (ev) => {
			if ($(ev.target).closest(".nc-person").length) return;
			frappe.set_route("Form", "NGO Shift", $(ev.currentTarget).data("shift"));
		});
		this.$root.find(".nc-person").on("click", (ev) => {
			const $p = $(ev.currentTarget);
			frappe.prompt(
				{ fieldname: "status", fieldtype: "Select", label: __("Status"), options: ["Signed Up", "Confirmed", "Attended", "No Show", "Cancelled"].join("\n"), default: $p.data("status") },
				(v) =>
					frappe
						.call({ method: "ngo_connect.api.set_attendance", args: { shift: $p.data("shift"), volunteer: $p.data("v"), status: v.status } })
						.then(() => this.load()),
				__("Attendance")
			);
		});
	}
};

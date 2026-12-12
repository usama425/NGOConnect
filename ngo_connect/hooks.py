app_name = "ngo_connect"
app_title = "NGO Connect"
app_publisher = "Usama Abdullah"
app_description = "Donors, grants and volunteers for non-profits: donor CRM, donations and tax receipts, pledges, restricted funds, grants, programs with indicators, volunteer shifts and portals"
app_email = "uabdullah425@gmail.com"
app_license = "MIT"
required_apps = ["frappe"]

add_to_apps_screen = [
	{
		"name": "ngo_connect",
		"logo": "/assets/ngo_connect/images/ngoconnect-logo.svg",
		"title": "NGO Connect",
		"route": "/desk/ngo-connect",
		"has_permission": "ngo_connect.utils.roles.has_app_permission",
	}
]

# Assets
app_include_css = "/assets/ngo_connect/css/ngo_connect.css"
app_include_js = "/assets/ngo_connect/js/ngo_connect.js"
web_include_css = "/assets/ngo_connect/css/ngo_connect_web.css"

# Installation
after_install = "ngo_connect.install.after_install"
after_migrate = "ngo_connect.install.after_migrate"
before_uninstall = "ngo_connect.install.before_uninstall"
before_tests = "ngo_connect.install.before_tests"

# Donor and volunteer portals
portal_menu_items = [
	{"title": "My Giving", "route": "/my-giving", "role": "NGO Donor"},
	{"title": "My Volunteering", "route": "/my-volunteering", "role": "NGO Volunteer"},
]

scheduler_events = {
	# recurring gifts, RFM segments, indicators, grant positions and reminders
	"daily": ["ngo_connect.tasks.daily"],
}

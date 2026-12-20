<div align="center">

<img src="ngo_connect/public/images/ngoconnect-logo.svg" width="72" alt="NGO Connect logo">

# NGO Connect

**Donors, grants and volunteers for non-profits, on Frappe**

Donor CRM & RFM Segments · LYBUNT / SYBUNT & Retention · Tax Receipts & Annual Statements · Pledges & Recurring Gifts · Restricted Funds · Campaigns · Grants with Budgets, Tranches & Reporting Calendars · Programmes & Logframe Indicators · Volunteer Shifts & Hours · Donation Page & Portals

![Frappe](https://img.shields.io/badge/Frappe-v14%20%7C%20v15%20%7C%20v16-0089FF?logo=frappe&logoColor=white)
![ERPNext](https://img.shields.io/badge/ERPNext-optional-2F9E44)
![Payments](https://img.shields.io/badge/Frappe%20Payments-optional-635BFF)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)

</div>

---

NGO Connect runs the fundraising, grants, programmes and volunteering of a charity or NGO in one Frappe app.

**Fundraising**
- Donors are scored by recency, frequency and value (RFM).
- Lapsed givers show up as LYBUNT and SYBUNT lists.
- Every gift is credited to a **fund**, so restricted money stays restricted.
- Gifts get numbered tax receipts, and each year ends with an annual giving statement.
- Pledges are paid oldest instalment first, recurring gifts draft each collection, and an employer's matching gift is drafted automatically.

**Grants and programmes**
- Grants carry budget lines, payment tranches and a reporting calendar that is made when the grant is awarded.
- Expenses are refused when they go beyond the variance the funder allows.
- Programmes track beneficiaries (only with their consent), services and logframe indicators. Indicators can calculate themselves from those records.

**Volunteers**
- People apply on a public page and get a portal account once approved.
- They sign up for shifts that match their skills and checks.
- Attendance turns into valued hours.

ERPNext is optional. When it is installed, gifts, grant tranches and grant expenses get draft Journal Entries. The Frappe Payments app is optional too. With a payment gateway, `/donate` takes card payments. Without one, it records a bank-transfer pledge.

## Table of contents

- [Features](#features)
- [Modules and DocTypes](#modules-and-doctypes)
- [Installation](#installation)
- [Getting started](#getting-started)
- [Funds](#funds)
- [Donors and analytics](#donors-and-analytics)
- [Gifts, receipts and statements](#gifts-receipts-and-statements)
- [Grants](#grants)
- [Programmes and indicators](#programmes-and-indicators)
- [Volunteers](#volunteers)
- [Donation page and portals](#donation-page-and-portals)
- [ERPNext accounting (optional)](#erpnext-accounting-optional)
- [Roles](#roles)
- [Reports, pages and print formats](#reports-pages-and-print-formats)
- [Automation](#automation)
- [Demo data](#demo-data)
- [Running tests](#running-tests)
- [Project structure](#project-structure)
- [License](#license)

## Features

### Fundraising
- **Donors**:
  - individuals, organisations, foundations, companies and government bodies
  - consent for email, post and text, and a do-not-contact flag
  - an address and a relationship manager
  - giving totals: lifetime, this year, last year, largest and average gift
  - a *Prospect*, *Active* or *Lapsed* status
- **RFM segments** (Champions, Loyal, Potential Loyal, New, At Risk, Cannot Lose, Hibernating, Lost) are recomputed every night for all donors.
- **Duplicates**: likely duplicates are found by normalised email, phone, name and postal code. One click merges two donors and their history.
- **Donations**:
  - cash, cheque, transfer, card, online, direct debit, payroll giving or in kind
  - a campaign, a fund, or a split across several funds
  - tributes ("in memory of"), anonymous gifts and the value of benefits received (e.g. a gala dinner)
  - refunds
- **Tax receipts**:
  - gifts from donors who want them get a receipt number on receipt, if the deductible amount is above the minimum
  - the thank-you email carries the receipt PDF
- **Matching gifts**: when an employee gives, a draft gift from the employer is made. It follows the employer's ratio and stays within its yearly cap per employee.
- **Pledges** with one-off, monthly, quarterly, half-yearly or yearly instalments. Payments are applied to the oldest instalment first. Unpaid pledges can be written off.
- **Recurring gifts** with day-of-month anchoring (a gift on the 31st falls on the 28th or 29th in February). Each collection is drafted for the treasurer to confirm. Recurring gifts can be paused and resumed.
- **Annual giving statements** per donor and fiscal year, built and emailed in bulk.
- **Campaigns** with goals, raised amount, donors, new donors, progress and return on cost.
- **Interactions** for major-donor work: calls, meetings, proposals and next steps.

### Funds
- **Fund types**: unrestricted, restricted and endowment.
- **Balances** are rebuilt from gifts and their fund splits, grant tranches, grant spending and releases.
- **Fund releases** move money out of a restricted fund once its condition is met, never more than the fund holds.

### Grants
- **Funders**, and grants that move from prospect to applied, awarded, active and closed (or declined or withdrawn).
- **On award**: a restricted fund is created, and a reporting calendar is made (quarterly, half-yearly or yearly interim reports plus a final report, each with its due date).
- **Budget lines** for personnel, travel, equipment, supplies, contractual work, other direct costs and indirect costs:
  - spent amount, variance and a status for each line
  - indirect costs are capped at the rate the funder allows
- **Tranches** expected, requested, received or overdue. Receiving one credits the grant's fund.
- **Expenses** are charged to a budget line within the grant period:
  - spending beyond the allowed line variance is refused unless an NGO Manager approves it
  - the receipt can be attached
- **Spending pace** compares the share of the budget spent with the share of the grant period gone. A grant is *On Track*, *Underspending* or *Overspending*.
- **Grant reports** carry period figures (spent in the period, spent to date, received to date) and a narrative. They are marked submitted, then accepted or sent back by the funder. Each one prints as a financial report.

### Programmes
- **Programmes and projects** with dates, budgets and reach targets.
- **Beneficiaries**: personal data is stored only with recorded consent. Each record has an age, household size, location, enrolment and exit.
- **Service records** (food parcels, training sessions, health checks…).
- **Logframe indicators** (output, outcome, impact):
  - a baseline and a target, rising or falling
  - results per period, and progress to target
  - a RAG status against the share of the project time gone
  - indicators can calculate themselves every night from active beneficiaries, enrolments, services of one type, or volunteer hours

### Volunteers
- **Applications** from `/volunteer` with skills, weekly availability, a preferred time and a motivation. Approval creates a website account.
- **Background checks** that expire after a set number of months.
- **Shifts** with the skills needed, a background-check requirement and a number of places:
  - no double booking across shifts
  - *Suggest Volunteers* ranks volunteers by skills, availability that day and time preference
- **The Shift Board** shows the week with fill status and one-click attendance.
- **Completing a shift** turns attendance into volunteer hours, approved automatically if you like.
- **Hours** logged on the portal wait for approval. All hours are valued at the hourly rate you set, to report the value of donated time.

## Modules and DocTypes

31 DocTypes in 5 modules. They are all prefixed **NGO**, because the Frappe *Non Profit* app has its own *Donor*, *Donation* and *Volunteer*.

| Module | DocTypes |
|---|---|
| **NGO Setup** | NGO Connect Settings, NGO Fund, NGO Campaign |
| **NGO Fundraising** | NGO Donor, NGO Donation (submittable, + Allocation), NGO Pledge (+ Instalment), NGO Recurring Donation, NGO Gift Statement (+ Line), NGO Interaction, NGO Fund Release (submittable) |
| **NGO Grants** | NGO Funder, NGO Grant (+ Budget Line, Tranche), NGO Grant Report, NGO Grant Expense (submittable) |
| **NGO Programs** | NGO Program, NGO Project, NGO Beneficiary, NGO Service Record, NGO Indicator (+ Result) |
| **NGO Volunteers** | NGO Volunteer, NGO Volunteer Skill (+ Skill Item), NGO Shift (+ Signup), NGO Volunteer Hours (submittable) |

## Installation

| Branch | Frappe | Python |
|---|---|---|
| [`version-16`](https://github.com/usama425/NGOConnect/tree/version-16) | v16 | 3.14 |
| [`version-15`](https://github.com/usama425/NGOConnect/tree/version-15) | v15 | 3.10 or newer |
| [`version-14`](https://github.com/usama425/NGOConnect/tree/version-14) | v14 | 3.10 or newer |

```bash
cd ~/frappe-bench
bench get-app https://github.com/usama425/NGOConnect --branch version-16   # or version-15 / version-14

bench --site your-site.local install-app ngo_connect
bench --site your-site.local migrate
```

On install, NGO Connect adds:
- **Roles**: NGO Manager, NGO Fundraiser, NGO Grants Officer, NGO Program Officer and NGO Volunteer Coordinator on the desk; NGO Donor and NGO Volunteer for the portals.
- **A General Fund** (unrestricted), which is the default fund for gifts.
- **Volunteer skills**: driving, first aid, teaching, cooking, fundraising, translation, IT support and event support.
- **With ERPNext installed**: an *Accounting* tab in NGO Connect Settings and account fields on funds (see below).

There are no other dependencies.

## Getting started

1. Open **NGO Connect Settings**. Set the organisation name, registration number, currency, fiscal year start, receipt wording and signatory, and the suggested amounts for `/donate`.
2. Add **funds** for money that is restricted, and **campaigns** for your appeals and events.
3. Record **donations** (or import donors and gifts with Frappe's Data Import). Each submitted gift gets its receipt and a thank-you email.
4. Add a **grant**, set its budget and tranches, and mark it *Active*. Its fund and reporting calendar appear, and expenses can be recorded against it.
5. Create a **project** with indicators. Then add **shifts** and share `/volunteer` and `/donate` on your website.

The **NGO Dashboard** brings it all together.

## Funds

| Movement | Effect on the fund |
|---|---|
| Received gift with this fund | + the part not split to other funds |
| Allocation row on any gift | + the row amount |
| Grant tranche received | + for the grant's fund |
| Grant expense submitted | − for the grant's fund |
| Fund release | − from the source fund, + to the target fund |

Balance = opening balance + income − spending − releases out + releases in. A gift with no fund goes to its campaign's fund, else to the default fund in settings.

## Donors and analytics

- **RFM**: each donor scores 1–5 on recency (days since the last gift), frequency (number of gifts) and value (total given). Each score is the donor's rank among all donors, in fifths, and ties share a score. The three scores map to a named segment.
- **Status**: a donor is *Lapsed* after a set number of months without a gift (18 by default), *Active* before that, and a *Prospect* until the first gift.
- **LYBUNT / SYBUNT**: LYBUNT donors gave **l**ast **y**ear **b**ut **u**nfortunately **n**ot **t**his year. SYBUNT donors gave **s**ome year before, but not last year or this year.
- **Retention**: the share of last year's donors who gave again, with new, reactivated and lapsed donors counted separately.
- **Gift pyramid**: gifts, donors and share of money by gift size.

## Gifts, receipts and statements

- **Deductible amount**: the gift less the value of any benefits received. It is zero for donors who do not want receipts.
- **Receipt numbers** come from a series with your prefix (`RCPT-2026-00001`). They are only given when tax receipts are on and the deductible amount reaches the minimum.
- **Refunding** a gift cancels it with the reason, and every total is rebuilt.
- **Annual statements**: *Annual Gift Statements* in settings builds one per donor who wants receipts for the chosen fiscal year, and can email them all. A sent statement does not change; void it and build a new one.

## Grants

| Check | Rule |
|---|---|
| Budget vs award | the budget lines cannot add up to more than the award |
| Indirect costs | indirect ≤ indirect rate × direct lines |
| Tranches | cannot add up to more than the award |
| Expense | the grant is awarded or active, the date is in the grant period, the budget line exists, and the line stays within budget × (1 + allowed variance), unless an NGO Manager approved it |
| Pace | On Track while % spent is within 15 points of % time gone |

## Programmes and indicators

**Progress** is `(latest − baseline) / (target − baseline)`, so it works for indicators that should fall (a dropout rate going from 40% to 10%) as well as rise.

**RAG** compares progress with the share of the project time gone:
- **Green**: within 10 points
- **Amber**: within 25 points
- **Red**: further behind

Calculated indicators add or update the current period's result (month, quarter or year end). A value typed in by hand for that period is never overwritten.

## Volunteers

**Match score** for a shift (0–100):
- 50 for the share of the needed skills the volunteer has
- 30 if they are available that weekday
- 20 if the shift is in their preferred time of day

Volunteers who would be double-booked, or who lack a cleared and valid background check for a shift that needs one, are left out.

## Donation page and portals

| Page | Who | What |
|---|---|---|
| `/donate` | everyone | amount buttons, campaign goals with progress bars, tributes, receipt and email consent |
| `/volunteer` | everyone | volunteer application |
| `/my-giving` | donors with a portal account | yearly totals, gifts with receipt PDFs, annual statements, regular gifts |
| `/my-volunteering` | approved volunteers | their shifts (withdraw), open shifts they qualify for (sign up), hours logged and pending |

**How `/donate` pays**:
- **With a gateway**: when the Frappe Payments app is installed and a *Payment Gateway* is named in settings, the donor is sent to the gateway. When the gateway confirms, the gift is submitted. NGO Connect reads the amount from the completed Integration Request, never from the browser.
- **Without a gateway**: the gift is recorded as *Pending Payment* and the donor sees your bank transfer instructions.

**Donor portal**: donors get access with *Invite to Donor Portal* on their record. The public endpoints are rate limited.

## ERPNext accounting (optional)

With ERPNext installed:
- **NGO Connect Settings** gets a company, a cost center, the bank or cash account for gifts, a default donation income account, and the account grant expenses are paid from.
- **Each fund** can have its own income account, expense account and cost center.

| Event | Draft Journal Entry |
|---|---|
| Gift received | Dr bank/cash · Cr each fund's income account (split gifts give one credit line per fund) |
| Grant tranche received | Dr bank/cash · Cr the grant fund's income account |
| Grant expense submitted | Dr the grant fund's expense account · Cr the paying account |

Entries stay drafts for the accountant to check and post. Cancelling the source deletes a draft entry; a posted one has to be cancelled in Accounting. Gifts in kind and gifts in a foreign currency are skipped, with a note on the gift.

## Roles

| Role | Can |
|---|---|
| NGO Manager | everything: settings, fund releases, approving over-budget grant expenses, merging donors |
| NGO Fundraiser | donors, gifts (and submitting them), pledges, recurring gifts, statements, campaigns |
| NGO Grants Officer | funders, grants, reports and expenses |
| NGO Program Officer | programmes, projects, beneficiaries, services and indicators; records grant expenses |
| NGO Volunteer Coordinator | volunteers, shifts and hours |
| NGO Donor / NGO Volunteer | the portals only |

## Reports, pages and print formats

**Pages**
- **NGO Dashboard**:
  - KPIs: raised this fiscal year and against last year to date, donors, retention, new donors, LYBUNT, open pledges, monthly recurring income, gifts to confirm, grants, reports due, beneficiaries, volunteers, applicants, hours and open shifts
  - charts: gifts by month and RFM segments
  - lists: campaigns, fund balances, grant pace, top donors and indicators behind target
- **Shift Board**: the week of shifts with fill status and attendance.

**Reports**
| Report | Shows |
|---|---|
| NGO Donor Retention | per year: donors, retained, new, reactivated, lapsed and retention % |
| NGO LYBUNT and SYBUNT | lapsing donors with last year's and their best year's giving, ready for an appeal |
| NGO Campaign Performance | raised against goal, donors, new donors, average gift, return on cost |
| NGO Gift Range Analysis | the gift pyramid for a period, campaign or fund |
| NGO Fund Balances | income, spending, releases and balance per fund, totals by fund type |
| NGO Grant Budget vs Actual | each line's budget, spending to a date, remaining and variance |
| NGO Grant Reporting Calendar | reports due, late and done, with funder and officer |
| NGO Volunteer Hours Summary | hours and their value by volunteer, project or month |
| NGO Indicator Progress | the logframe: baseline, target, latest value, progress and RAG |

**Print formats**
- NGO Donation Receipt
- NGO Annual Gift Statement
- NGO Grant Financial Report
- NGO Volunteer Certificate (certificate of appreciation with the hours given)

**Workspace**: six number cards, four charts, shortcuts and links to every list and report. On Frappe v16, a dock with one sidebar per module.

## Automation

A nightly job:
- drafts due recurring gifts
- recomputes RFM segments and donor status
- refreshes active grants (tranche status and pace) and calculates indicators
- closes campaigns that have ended
- sends reminders:
  - pledges with overdue instalments go to the relationship manager
  - grant reports due within 14 days go to the grants officer
  - background checks expiring within 30 days go to the coordinators
  - volunteers get an email the day before their shift

Settings has a *Run Nightly Jobs Now* button.

## Demo data

*NGO Connect Settings → Load Demo Data* creates:
- three funds and three campaigns
- forty donors with two years of gifts, including gala gifts with benefits and a foundation gift to a restricted fund
- an employer that matches its staff's gifts
- a quarterly pledge half paid, and five monthly recurring gifts
- an active grant with budget, a received tranche, expenses and an accepted first report
- a water project with thirty beneficiaries, services and three indicators (one falling)
- nine volunteers with completed and upcoming shifts

It then works out RFM segments, indicators and last year's statements. Thank-you emails are not sent for demo gifts.

## Running tests

```bash
# pure logic: RFM, retention, schedules, grants, indicators, matching, de-duplication (no database)
bench --site your-site.local run-tests --app ngo_connect --module ngo_connect.tests.test_calculations

# integration: gifts, funds, pledges, recurring, statements, grants, programmes, volunteers, donation page
bench --site your-site.local run-tests --app ngo_connect --module ngo_connect.tests.test_ngo_connect
```

## Project structure

```
ngo_connect/
├── api.py                  # donation and volunteer pages, portals, dashboard, shift board, settings buttons
├── hooks.py · install.py · tasks.py
├── utils/
│   ├── donors.py           # RFM, segments, LYBUNT/SYBUNT, retention, gift ranges (pure)
│   ├── schedules.py        # pledges, allocation, recurring dates, fiscal years, receipts, matching (pure)
│   ├── grants.py           # variance, pace, indirect costs, reporting calendars, fund balances (pure)
│   ├── programs.py         # indicator progress, RAG, ages (pure)
│   ├── volunteers.py       # shift hours, overlaps, matching, checks (pure)
│   ├── dedupe.py           # duplicate donors (pure)
│   ├── fundraising.py · funds.py · grant_ops.py · program_ops.py · volunteer_ops.py
│   ├── payments.py         # /donate and the Frappe Payments handshake
│   ├── portal.py           # donor and volunteer portals
│   ├── erpnext.py          # optional accounting fields and draft journal entries
│   └── notify.py · reports.py · demo.py · settings.py · roles.py
├── ngo_setup/ ngo_fundraising/ ngo_grants/ ngo_programs/ ngo_volunteers/
├── www/                    # donate, volunteer, my-giving, my-volunteering
├── templates/emails/       # thank you with receipt, statement, shift reminder
└── tests/
```

## Contributing

Bug reports, ideas and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for the development setup, code style and how to run the tests, and use the [issue forms](https://github.com/usama425/NGOConnect/issues/new/choose) to report a bug or request a feature.

Security problems should be reported privately as described in [SECURITY.md](SECURITY.md).

## License

MIT. See [license.txt](license.txt).

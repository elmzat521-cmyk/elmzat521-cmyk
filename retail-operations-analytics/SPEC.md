# Decision brief

**User** — A service manager deciding which appointment lengths to offer from a waitlist at the start of the day.

**Question** — How much unbooked time can one provider actually use for consecutive appointments of a given length? Compare 30, 45 and 60 minutes under the same schedule. Keep each scenario separate.

**Inputs** — Fictional provider shifts, breaks and bookings. Times are local whole minutes. One provider has one shift per day. One service occupies one provider continuously, including setup. All providers qualify. Only confirmed bookings block time. A cancellation recorded before the snapshot releases its interval.

**Flow** — Python generates reproducible schedules. SQLite merges occupied intervals and extracts the gaps per shift. Python measures capacity, exports an audit CSV and builds a standalone HTML report. The report filters by site, day and duration.

## Acceptance criteria

- Three separate 20-minute gaps yield zero 45-minute appointments. A single 60-minute gap yields one, with 15 minutes left.
- Never combine gaps across staff, dates or breaks. Merge nested, touching and overlapping blocks before counting minutes. Reject invalid times, unknown statuses and orphan bookings.
- For every shift and duration, scheduled minutes equal occupied minutes (including breaks) plus usable minutes plus remainder. A gap may fit multiple services.
- Totals in the report must reconcile to the gap ledger. Identical seeds must reproduce the files. The report must work offline and clearly label synthetic results.
- No personal records, financial projections or assumptions of actual demand. Show a feasible start and finish on a specific provider's schedule.

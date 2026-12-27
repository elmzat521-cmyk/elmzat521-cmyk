# Retail Operations Analytics
## How many appointments actually fit?

A stylist with three separate 20-minute gaps has an hour free. A 45-minute service still won't fit. I built this case study to see how much that distinction changes a front desk's waitlist decisions.

**In this simulation, the daily total suggests 743 extra 45-minute appointments. The actual gaps fit 461.** Pooling time within individual shifts overstates capacity by 282 slots, or 61% relative to the feasible count. No time was pooled across providers.

### Run locally

Python 3.9+ with SQLite 3.25+ and a browser. No packages, account, API key or network connection required after download.

```sh
# From the repository root
cd retail-operations-analytics
python3 capacity.py
python3 -m unittest -v
```

Open **output/capacity.html** in a browser. Choose a site, date and service length. The report shows possible starts, provider IDs and the reasons some time remains unused. The two CSVs in the same folder give the input schedule and a gap-by-gap audit trail.

### What the simulation shows

Three fictional sites, four providers per site and 14 days give 168 shifts, 1,034 free gaps and 36,640 free minutes. Each row below is a separate scenario using the same shifts.

| Service | Feasible slots | Usable minutes | Too short for one service | Remainder in longer gaps | Share of free time usable |
| --- | ---: | ---: | ---: | ---: | ---: |
| 30 min | 877 | 26,310 | 6,610 | 3,720 | 71.8% |
| 45 min | 461 | 20,745 | 11,490 | 4,405 | 56.6% |
| 60 min | 273 | 16,380 | 17,070 | 3,190 | 44.7% |

For a 45-minute waitlist, the front desk could start with **356 gaps** that fit at least one service. Some fit more than one. For example, site A, provider A1 on 1 June has 10:15–13:00 free. That fits 10:15, 11:00 and 11:45 starts, leaving 30 minutes before lunch.

**Decision:** show continuous openings by service length when offering appointments. A shorter service may use a leftover gap if a customer wants it. The table cannot predict demand or revenue. To evaluate a pilot, track accepted offers per eligible gap and how often staff must correct a proposed time.

### How to audit the result

1. [Python](capacity.py) generates eight-hour shifts with a 30-minute break and simulated bookings using seed 42. Cancellations known before opening release time.
2. [SQLite](gaps.sql) scans each shift in start order. It tracks the furthest occupied end so that overlaps, nested records and touching intervals cannot create false openings.
3. For each gap of length `g` and service of length `d`, count `g // d` complete slots. The pooled comparison rounds down once per shift instead. Usable share divides minutes in feasible slots by all free minutes.
4. [Tests](test_capacity.py) check the SQL against a separate minute-by-minute calendar, verify data validation, and reconcile the HTML data with the CSV ledger. See the [decision brief](SPEC.md) for scope and acceptance criteria.

The service time includes setup. Each provider can deliver every service. Starts can fall anywhere inside a gap. The model excludes shared equipment, customer preferences and mixed-service optimisation. All schedules are fictional. No employer, employee or client records are included.

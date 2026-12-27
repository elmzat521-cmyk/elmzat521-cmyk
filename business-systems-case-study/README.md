# Relay · Booking changes across venues

**Can a client change venues without losing their original booking if someone else takes the equipment first?**

A studio and an engineer are both free at 13:00. The audio rig is booked until 14:00, just as the engineer starts another session. The first hour when all three are free is 15:00. What happens if another desk books the rig while the client decides?

[Open the demo file](demo.html) · [Requirements and decisions](REQUIREMENTS.md) · [Acceptance tests](UAT.md)

## Try the failure path

Download [demo.html](https://github.com/elmzat521-cmyk/elmzat521-cmyk/raw/refs/heads/main/business-systems-case-study/demo.html) and open it in a browser. The offline file replays outcomes computed by Python and SQLite. It makes no network requests.

1. Start with **Recording** at **South**. Inspect the 13:00 equipment conflict.
2. Choose **Next available · 15:00**, tick **Simulate a late conflict**, then **Confirm move**. North at 10:00 stays confirmed.
3. Select **Try another scenario** and confirm without a conflict. Five recipients appear in the notification queue.
4. Switch to **Training**. A 14:30 class runs into the 15:30 projector booking. The same rule handles a different service and duration.

## Process design

The assumed manual process releases the old room before staff and equipment are secured. The proposal keeps the existing booking until the replacement and its handover are recorded together. A client can decline a provisional offer without any change to the calendar.

[AS-IS BPMN](as-is.bpmn) and [TO-BE BPMN](to-be.bpmn) are descriptive models with diagram coordinates. The decision path is summarised below.

```mermaid
flowchart TD
    A[Check room, staff and equipment] --> B{All free?}
    B -->|No| C[Show blockers and next opening]
    B -->|Yes| D{Client accepts?}
    D -->|No| E[Keep original]
    D -->|Yes| F[Lock writer and recheck latest state]
    F --> G{Revision and resources valid?}
    G -->|No| H[Reload confirmed booking]
    G -->|Yes| I[Update booking, record history and queue notices]
    I -->|Commit| J[Show receipt]
    I -->|Failure| K[Roll back all writes]
    K --> H
```

## System design

The coordinator submits a booking ID, destination, start time, expected revision, operator and unique request ID. The service derives the resource bundle and duration. Every resource must be available for the whole interval. A booking ending at the proposed start is allowed.

| Component | Responsibility |
| --- | --- |
| [Booking service](booking.py) | Preview conflicts, validate bundle membership, reject stale changes and return a receipt |
| [SQLite database](schema.sql) | Store bookings, resource calendars, change history and pending notices in one transaction |
| [Demo builder](build_demo.py) | Execute independent scenarios and embed their observed results in [the interface](template.html) |
| Future delivery worker | Read committed notices, resolve the old and new details from the change log and track delivery separately |

```mermaid
erDiagram
    SERVICE ||--o{ BUNDLE : configures
    BUNDLE ||--|{ MEMBER : contains
    RESOURCE ||--o{ MEMBER : fills
    RESOURCE ||--o{ BUSY : blocks
    BUNDLE ||--o{ BOOKING : supplies
    BOOKING ||--o{ CHANGE_LOG : records
    CHANGE_LOG ||--|{ OUTBOX : queues
```

**Consistency.** Availability is derived from bookings and external busy intervals. The write transaction acquires a SQLite writer lock before checking the booking revision and all resource calendars again. A second operator must refresh if the revision changed. Retrying an identical committed request returns its receipt. Changing its payload is rejected.

**Handover.** The queue combines the client, both desks and both staff members. A same-site move produces three unique recipients. A cross-site move produces five. Queue insertion failure rolls back the move. Delivery itself is outside the prototype.

## Reproduce

From this directory, with Python 3.9+ and its standard library, run

```sh
python3 booking.py
python3 -m unittest -v
python3 build_demo.py
```

Ten automated tests passed, including a two-connection race and a forced queue failure. The builder checked 42 proposed changes across two sites and two services. Nine were initially available. Each of those nine was also tested with a late equipment conflict. These counts describe the synthetic fixtures only.

This is a one-day, single-database prototype. The HTML resets between attempts. Real staff have not signed off on the assumptions. The [scope and open questions](REQUIREMENTS.md#boundaries-for-the-pilot) cover setup time, substitutions and external integration.

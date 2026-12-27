# Change request · Move one confirmed booking

**Decision owner** — venue operations lead. **Users** — the coordinator who confirms a change, the client, and staff at each affected site. This is a fictional service design exercise. The workflows and business rules are assumptions to validate with those roles.

## Current and proposed processes

| Step | AS-IS assumption | Failure | TO-BE control |
| --- | --- | --- | --- |
| Enquiry | Coordinator checks a room calendar | A free room can lack staff or equipment | Check one qualified bundle at the target site |
| Offer | Client considers a time over the phone | Someone else can book the kit | Mark the offer as provisional and recheck on acceptance |
| Change | Desk releases the old room, then edits three calendars | Customer can lose both slots | Update the booking, history and notification queue in one transaction |
| Handover | Desk forwards a message to the new team | Old team still expects the client | Build the recipient set from both versions and remove duplicates |

The pivotal trade-off is whether to reserve capacity while the client decides. A temporary hold would reduce lost offers but needs expiry, fairness and recovery rules. The prototype deliberately accepts a lost offer in exchange for keeping the original booking until confirmation succeeds.

## Stories and acceptance criteria

| ID | As a user, I want… | Given / when / then | UAT |
| --- | --- | --- | --- |
| BR1 | As a coordinator, I want a complete availability check. | Given a configured room, specialist and kit, when any resource overlaps, then identify the blocker. Adjacent bookings are allowed. | 01, 02 |
| BR2 | As a client, I want to keep my existing reservation until the new one is secure. | Given an available preview, when a second party books the kit first, then reject my move and retain my original allocation. | 03 |
| BR3 | As a coordinator, I want to avoid overwriting a colleague’s change. | Given two desks working from the same revision, when one succeeds, then the other must refresh. | 04 |
| BR4 | As an operations lead, I want a traceable handover. | Given an accepted change, when it commits, then one history record and one pending notice per affected recipient exist. If queuing fails, roll back all writes. | 05, 06 |
| BR5 | As a desk operator, I want safe retries. | Given an uncertain acknowledgement, when I retry the same request ID and payload, then return the first receipt. Reject ID reuse for different inputs. | 07 |
| BR6 | As a trainer, I want the service duration preserved. | Given a 90-minute class, when I select a new start, then check all 90 minutes and prevent finishing after closing. | 08 |

## Boundaries for the pilot

One fictional day, 09:00–18:00 local time, 30-minute start increments. Each site supplies one approved bundle per service. All three resources are exclusive for the full session. The client accepts the new slot verbally before the coordinator confirms. Clients are represented by anonymous role IDs. No payment, message delivery, authentication, travel buffer or external calendar is implemented.

Before rollout, ask staff which resource substitutions are valid, how much setup time is needed and who handles failed delivery. Measure the share of accepted offers lost at confirmation, failed handovers and duplicate notifications. No operational improvement has been measured.

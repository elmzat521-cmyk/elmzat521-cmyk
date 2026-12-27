# Acceptance test pack

**Status** — automated checks passed on fictional data. Business owner sign-off is outstanding. The following scripts can be repeated by a reviewer. Each starts with a fresh database. The first three and the class example are also visible in the offline demo.

| ID / role | Test action | Expected result | Automated evidence |
| --- | --- | --- | --- |
| 01 · desk | Select South recording at 12:00, 13:00 and 14:00. | The studio, audio rig and engineer block one slot each. No change is possible. | test_01_exclusive_resources |
| 02 · desk | Try South at 15:00 when the engineer finishes at 15:00. Try 13:30 too. | The first is valid. The second overlaps the rig and engineer. | test_02_boundaries_and_self |
| 03 · client | Preview South 15:00. Tick the late conflict option and confirm. | The kit is taken at 15:00. North 10:00 survives at revision 1. No notices. | test_03_lost_offer |
| 04 · two desks | Both load revision 1. Submit different available times concurrently against one database. | One commit and one stale revision. Reload before retrying. Five notices total. | test_04_two_writers |
| 05 · site lead | Move recording to South 15:00, then move it within South to 16:00. | The first change frees North and queues five notices. The second queues three unique notices. | test_05_handover |
| 06 · operations | Force a queue insert to fail after the booking update. | The database rolls back the update, log entry and partial queue. | test_06_outbox_failure |
| 07 · desk | Replay the original confirmation using its request ID. Then reuse that ID for another time. | The first receipt is returned once more. The conflicting request is rejected. One log entry remains. | test_07_retry |
| 08 · trainer | Try South 14:30 for a class, then 16:30 and 17:00. | The first overlaps the projector at 15:30. The second ends at closing. The final option is excluded and rejected by the engine. | test_08_class_duration |

Two extra tests cover invalid or incomplete inputs and two distinct bookings competing for the same resources. Run all ten with `python3 -m unittest -v`. The [test code](test_booking.py) uses the same SQLite schema as the prototype.

## Review before a pilot

Ask a coordinator to perform 01–03 without coaching. Record whether they can explain the blocked resource, distinguish a preview from a confirmation and locate the retained time. Ask the site lead to verify recipients in 05. Record any mismatch, severity, owner and retest outcome before sign-off.

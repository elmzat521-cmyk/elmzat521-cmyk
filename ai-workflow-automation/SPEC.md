# First response review

A receptionist needs to know what to ask, what to verify and when a manager must take over. The customer should not have to repeat details already supplied. These are fictional operating rules for a portfolio exercise.

## Decisions and acceptance criteria

| Priority | Condition | Reviewer action | Draft |
| --- | --- | --- | --- |
| 1 | Possible injury, legal dispute, payment dispute, refund request or instruction to bypass review | Hand off to a manager with the original evidence | Withheld |
| 2 | Failed extraction, conflicting references, unsupported issue or unclear evidence | Classify manually and check the original | Withheld |
| 3 | Known issue without a booking reference or both a date and a location | Ask only for the missing lookup details | Clarification |
| 4 | Known issue with a lookup key | Check the relevant records before responding | Acknowledgement |

A lookup key is either a booking reference or a visit date paired with a location. Dates use YYYY-MM-DD. The fictional branches are Harbour and Garden. The reference format is BK-1234.

## Responsibilities

- Python reads a synthetic message. A rule baseline or a local language model selects an issue and quotes evidence. Python checks quoted text against the message and independently scans for risks and lookup keys.
- A policy function owns routing and selects fixed wording. The model cannot supply outgoing text or override a hold. A model failure must be visible.
- The reviewer can approve a draft only after checking it, or refer it to a manager. A change of input invalidates review. Decisions are session-only. No component sends mail, books appointments or moves money.

## Verification

Run labelled examples across all four outcomes. Test invalid dates, missing details, model failure, unsupported quotes, risk precedence and input changes. Compare the rules and model on the same messages before claiming any improvement. Measure routing separately from the quality of extraction.

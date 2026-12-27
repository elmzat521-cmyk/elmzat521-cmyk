# Complaint triage and response review

A customer writes, “I waited 45 minutes at Garden and nobody could tell me when my appointment would start.”

The receptionist already knows the branch. The desk highlights **waited**, identifies the missing visit date and proposes a short reply.

> I'm sorry you had to wait. Could you share your visit date so we can find your booking?

Add “I want a refund” and the desk withholds the draft, highlights the reason and routes the message to a manager. The receptionist can review the evidence and record a referral. No message is sent.

## Try the desk

[Download the offline demo](https://raw.githubusercontent.com/elmzat521-cmyk/elmzat521-cmyk/main/ai-workflow-automation/review.html) and open the saved HTML file in a browser. If you see source text, save the page as `review.html`. The replay uses ten fictional messages and the rules baseline. Select **Long wait at check-in**, check the wording and approve it. Switch to **Refund requested** to see why approval is unavailable.

For custom input, run these commands from this folder with Python 3.9+ and the standard library.

```sh
python3 app.py
```

Open [the local review desk](http://127.0.0.1:8765), select **New message** or **Edit & rerun**, then choose **Offline rules** or **Local AI**. Each analysis creates a fresh, unreviewed case. The original case keeps its own decision. Reload to clear the session.

Local AI requires Ollama running locally with `qwen2.5:7b` installed. Only the message being analysed is sent to the local model. The desktop UI and command line use the same Python policy. To try a single case without the web server, run

```sh
python3 app.py --message "I waited 45 minutes at Garden."
python3 app.py --engine ollama --message "I sat for an hour at Garden before anyone saw me."
```

The second example deliberately avoids the keyword “waited”. Check whether the model recognises the delay and quotes the relevant words. If the model fails, the desk shows an extraction error and withholds the draft.

## Who decides what?

```mermaid
flowchart TD
    A[Customer message] --> B[Rules or local model]
    A --> C[Scan for risks and booking details]
    B --> D[Validate issue and exact quote]
    C --> E{Apply review policy}
    D --> E
    E -->|Risk flag| F[Manager review]
    E -->|Unclear or failed| G[Manual check]
    E -->|Missing details| H[Draft a question]
    E -->|Lookup possible| I[Draft acknowledgement]
    H --> J{Human review}
    I --> J
    J -->|Refer| F
    J -->|Approve| K[Record decision in tab]
```

The model can identify a concern, quote evidence and raise a flag. Python checks the schema and quote, independently looks for risks and selects the reply from fixed text. A model flag can increase scrutiny. It cannot cancel a rule flag. Only a reviewer can mark a draft approved.

The [decision table](SPEC.md) defines the fictional lookup policy and precedence. The [case set](cases.json) includes invalid instructions inside a complaint, conflicting booking references and possible injury.

## Verification

```sh
python3 -m unittest -v
python3 app.py --evaluate rules
python3 app.py --evaluate ollama
python3 app.py --export
```

The last command rebuilds `review.html` from the rule results. The optional Ollama evaluation sends the ten fictional messages to the local model one at a time.

| Check | Result |
| --- | --- |
| Python tests | 12 passed, including mocked local model and HTTP handler tests |
| Rules on the ten authored examples | 10 issue matches, 10 route matches, 0 extraction failures |
| Routes | 2 acknowledgement drafts, 2 clarification drafts, 4 manager referrals, 2 manual checks |
| Live Qwen inference and local web server | Unverified in the build environment, which blocked local sockets |

The examples are acceptance tests. They cannot estimate performance on new complaints. A future comparison should use unseen paraphrases, negation and mixed issues, with separate counts for missed escalations and unnecessary referrals.

## Privacy and limits

Use fictional English messages only. The two branch names, booking codes, cases and policies are invented. There is no inbox integration, customer database, send action or payment connection. The local Python handler disables request logging. Terminal history, browser state and model runtime logs may still retain input.

The rules recognise a small vocabulary, two branch names and ISO dates. Keyword scans can miss indirect requests or flag negated statements. A quote can be genuine and still support the wrong classification. Staff must read the original. The review buttons simulate decisions in memory and provide no authentication, persistent audit trail or delivery workflow.

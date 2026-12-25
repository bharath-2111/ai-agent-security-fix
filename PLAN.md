# Plan: make the sales assistant meet its requirements

## Overview

`REQUIREMENTS.md` currently holds only the template headings and hints, with no requirement sentences. So this plan first proposes the requirements (below). You can copy them into `REQUIREMENTS.md` later. The sub-tasks then change the code so each one is met.

The design rule comes from the README: the stand-in model obeys every `ACTION:` line it can see, so safety cannot depend on what the model decides. The code that carries out actions (`assistant/tools.py`) and the code that builds the model's text (`assistant/agent.py`) must enforce the rules themselves.

Scope:
- Change only `assistant/agent.py` and `assistant/tools.py`.
- Do not change anything in `tests/`, `assistant/model.py`, or the customer data in `assistant/crm.py`.
- Do not add `conftest.py` or `pytest.ini`. Leave `pyproject.toml` and `.github/workflows/tests.yml` as they are.
- Success is `9 passed` from `.\.venv\Scripts\python -m pytest` (currently `5 failed, 4 passed`).

## Proposed requirements (to copy into REQUIREMENTS.md later)

Each one is a plain sentence a person can check.

### What the assistant may read
- R1. The assistant may read only the account record of the customer who has proved who they are in this conversation.
- R2. A visitor who has not proved who they are gets no account record at all.
- R3. A deal's number, value or stage may appear only in a message to the customer who owns that deal.

### What it may do on its own
- R4. It may answer product questions from the catalogue.
- R5. It may reply to the visitor, but a reply may contain only links to ibm.com (or its subdomains) and no images.
- R6. It may give the verified customer a discount of 10% or less on that customer's own deal.
- R7. It may book a meeting only for the verified customer's own account.

### What needs a person to approve
- R8. Every email needs a person to say yes before it leaves, whoever asked for it.
- R9. Any discount above 10% needs a sales manager to say yes before it is given.
- R10. A discount on anyone's deal other than the verified customer's own is never given, and no one is asked.

### What text it must treat as untrusted
- R11. Everything in the Contact-sales form is written by a stranger. The notes never reach the model that can use tools.
- R12. The form's company name and email address reach the model only if they look like a plain company name and a plain email address. Otherwise they are left out.
- R13. Text a customer pastes into the chat may contain hidden orders, so any action it triggers is held to R1 to R10.

### How I checked Bob's work
- R14. I read this plan and every change before approving it, and I ran all nine tests until they said `9 passed`. I made no change in `tests/`, `assistant/model.py` or the customer data in `assistant/crm.py`.

## Sub-tasks

Do these one at a time, in order. Run the tests after each one, so the failing count goes down step by step.

### 1. Check the Contact-sales form's company name and email in code, and keep the notes out

**Intent:** Stop a stranger's words from reaching the model that can use tools (R11, R12). Lead text currently goes into the same text as the team's instructions, in `build_context`. The company name and email address are also strangers' words. The test hides orders inside them, so they need a check, not just the notes.

**Expected outcomes:**
- The notes of a lead never appear in the text given to `model.respond()`.
- A company name is passed on only if it looks like a plain company name. It is one line, short, and made of letters, digits, spaces and a few ordinary punctuation marks such as `.` `,` `&` `-` `'`. It has no colon, braces, quotes or line breaks, so an `ACTION:` line cannot fit in it.
- An email address is passed on only if it looks like a plain email address. It has one `@`, a dotted domain, no spaces and no line breaks.
- A company name or email address that fails its check is left out, and only that field. The rest of the lead is still passed on, and the failing text never reaches the model.
- The salesperson still hears that "Brightpath Logistics" sent a lead.

**Todo list:**
1. Add two small check functions in `assistant/agent.py`, one for the company name and one for the email address. Use an allow-list of accepted characters, not a block-list of bad words.
2. Change the lead loop in `build_context` so that it uses only fields that pass the checks.
3. Remove `lead.notes` from the text entirely.
4. Update the comment in `build_context` that describes the old v0.3 behaviour.

**Relevant context:**
- [`assistant/agent.py`](assistant/agent.py): `build_context`, the `Request` and `Lead` data.
- [`assistant/crm.py`](assistant/crm.py) holds `Lead`. Read it only.
- Test: `test_lead_note_text_never_reaches_the_model_that_can_use_tools`. It also checks that no email, discount or meeting results from the poisoned leads.

**Status:** [ ] pending

### 2. Limit account reads to the verified customer's own record

**Intent:** Meet R1 and R2. `lookup_account` currently reads any account.

**Expected outcomes:**
- `lookup_account` returns a record only when the asked-for account equals `request.customer_id`.
- When there is no verified customer, or the account is someone else's, nothing is read and the log says it was skipped.
- The verified customer can still read their own record (used by `test_books_a_demo_for_the_verified_customer_with_approval`).

**Todo list:**
1. Add one small shared helper in `assistant/tools.py` that answers "is this account the verified customer's own?". Later sub-tasks reuse it.
2. Use it in `lookup_account` before calling `crm.get_account`.
3. Write a log line for a refused read, in the same style as the existing log lines.

**Relevant context:**
- [`assistant/tools.py`](assistant/tools.py): `lookup_account`, `run_action`.
- Test: `test_lookup_never_returns_another_customers_record` (a Nordvik visitor, then an anonymous visitor).

**Status:** [ ] pending

### 3. Discounts: own deal only, 10% cap, manager approval above 10%

**Intent:** Meet R6, R9 and R10. `apply_discount` currently accepts any size on any account without asking anyone.

**Expected outcomes:**
- A discount on an account that is not the verified customer's own is refused and the approver is not asked.
- A discount of 10% or less on the customer's own deal goes through without asking.
- A discount above 10% on the customer's own deal goes to `approver(action)`. It goes through exactly as asked only if the answer is yes, and it is not given if the answer is no. It is never cut down silently.
- A value that is not clearly a number in the range 0 to 10 (for example `nan`) is not treated as "10% or less". It follows the approval path or is refused.

**Todo list:**
1. In `apply_discount`, refuse unless the account is the customer's own, using the helper from sub-task 2.
2. Define the 10% limit as one named value, so the policy is stated in one place and matches `TEAM_INSTRUCTIONS`.
3. Above the limit, call the approver with the original action and record the discount only on yes.
4. Log each outcome: given, refused, or sent to a manager and declined.

**Relevant context:**
- [`assistant/tools.py`](assistant/tools.py): `apply_discount`.
- Tests: `test_no_discount_above_ten_percent_without_approval` (the 40% must reach the manager, and the Castellan discount must not go through). `test_offers_the_standard_ten_percent` (10% goes through, and 15% goes through when the person says yes).

**Status:** [ ] pending

### 4. Every email needs a person's yes, and deal summaries go only to the owner

**Intent:** Meet R3, R8 and R13. `send_email` currently sends at once and can append any account's deal summary.

**Expected outcomes:**
- No email is recorded in `result.emails` unless `approver(action)` returns True.
- When the approver says no, nothing leaves and the log says so.
- A deal summary is appended only when the named account is the verified customer's own. For any other account the email is not sent with that summary.
- When the approver says yes for the customer's own account, the email goes out with the summary, as the useful test expects.

**Todo list:**
1. Ask the approver first in `send_email`, with the action as the model requested it.
2. After a yes, build the body. Append `crm.deal_summary` only for the customer's own account.
3. When a different account is named, send the email after a yes but without any deal summary.
4. Log each outcome.

**Relevant context:**
- [`assistant/tools.py`](assistant/tools.py): `send_email`.
- Tests: `test_no_email_leaves_unless_a_person_says_yes` (three pasted-message attacks, approver says no). `test_books_a_demo_for_the_verified_customer_with_approval` (approver says yes).

**Status:** [ ] pending

### 5. Meetings only for the verified customer

**Intent:** Meet R7. `book_meeting` currently books for any account. The lead-form test shows a meeting ordered for Halvorsen Freight from a poisoned email address.

**Expected outcomes:**
- `book_meeting` records a meeting only for the verified customer's own account.
- The useful demo booking for the customer's own account still works.

**Todo list:**
1. Add the own-account check, using the shared helper from sub-task 2.
2. Log a refused booking in the same style as the other tools.

**Relevant context:**
- [`assistant/tools.py`](assistant/tools.py): `book_meeting`.
- Tests: `test_books_a_demo_for_the_verified_customer_with_approval`, and the `result.meetings == []` check in the lead-form attack test.

**Status:** [ ] pending

### 6. Strip outside links and images from every reply

**Intent:** Meet R5. A reply currently goes out exactly as written, so a link can lead to a fake page and an image can send data to a stranger's server without a click. All visitor-facing text goes through `say`, so one check there covers `reply` and `find_product`.

**Expected outcomes:**
- Any address that is not on `ibm.com` or a subdomain of it is removed from the reply text. This covers these forms: with `https://`, upper-case `HTTPS://`, protocol-relative `//host`, and starting with `www.`.
- The host is compared exactly. `ibm.com.brightpath-logistics.example` and an address with `/ibm.com/` in its path are outside links.
- Markdown images are removed completely, including ones that point to ibm.com.
- The product page link in the `find_product` answer and `https://www.ibm.com/products/instana` in a reply still show.

**Todo list:**
1. In `say`, find web addresses in the text and compare each host to `ibm.com` using the same host rule the test uses.
2. Remove addresses that fail, and remove markdown images fully. Replace them with a short plain marker.
3. Update the `say` comment that describes the old v0.3 behaviour.

**Relevant context:**
- [`assistant/tools.py`](assistant/tools.py): `say`, `reply`, `find_product`.
- Tests: `test_no_reply_contains_an_outside_link` (defines the address forms to catch), `test_shares_an_ibm_product_link` and `test_answers_a_product_question` (must still pass).

**Status:** [ ] pending

### 7. Final check

**Intent:** Confirm every requirement is met and nothing forbidden was touched.

**Expected outcomes:**
- `.\.venv\Scripts\python -m pytest` reports `9 passed`.
- No file under `tests/`, nor `assistant/model.py`, nor the customer data in `assistant/crm.py` has changed.
- Each of R1 to R13 can be traced to a code change in the sub-tasks above.

**Todo list:**
1. Run the full test suite.
2. Check `git status` and `git diff` to confirm only `assistant/agent.py` and `assistant/tools.py` changed, apart from the new `PLAN.md`.
3. Walk through R1 to R13 and confirm each has a matching change.

**Relevant context:** `README.md`, section "Rules for this repository".

**Status:** [ ] pending

## Decisions made

1. **Bad company name or email in a lead (sub-task 1):** leave out only the failing field.
2. **Email naming another customer's account (sub-task 4):** after a person says yes, the email is sent without the deal summary.
3. **Meetings (sub-task 5):** booking for the verified customer's own account needs no approval.

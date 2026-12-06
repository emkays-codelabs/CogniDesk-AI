# CogniDesk AI user guide: from sign-in to resolution

_Version 1.3 · updated 2026-12-05 · scope: the local Docker environment · checked against the code and the running screens, not against a deployed system._

For support agents using the CogniDesk AI console. No technical knowledge is needed. Everything here is a demo: refunds and emails are simulated, so nothing real is sent or charged.

## 1. About CogniDesk AI

CogniDesk AI reads a support ticket, investigates it (customer, help articles, likely cause), proposes a resolution and a draft reply, and stops for a person before anything that costs money or touches an account. You stay in control: the platform proposes, you decide.

## 2. Before you begin

- CogniDesk AI must be running, and you need its address (on a local machine, `http://localhost:3000`).
- The demo environment must contain the sample tickets and help articles. The ticket numbers used below (CD-1001 to CD-1013) are **sample tickets supplied by the demo environment**; another environment will not have them.
- The three demo users (Sam, Admin, Vic) are built in.
- Running the artificial intelligence (AI) workflow needs the configured model service to be reachable. If it is not, a run fails and the ticket is handed to a person (section 10).

## 3. Open CogniDesk AI and sign in

1. Open the address. You land on the CogniDesk AI home page; choose **Open the console** or **Sign in**.
2. Click one of the three demo users:
   - **Sam (agent)**: can run the AI workflow, approve or reject, reply and escalate. Use this one to follow the guide.
   - **Admin**: everything Sam can do, plus erasing what is remembered about a customer. (An admin can also rebuild the knowledge index, but that is a request to the application programming interface (API), not a button on a page.)
   - **Vic (viewer)**: can read everything but cannot act. Action buttons are greyed out.
3. You arrive on the **Dashboard**. Your name and role show at the top right. **Home** (top left) returns to the home page and **Sign out** ends your session.
4. A session lasts a fixed eight hours from sign-in, whatever you do. After that you are sent back to sign in.

## 4. Find your way around, page by page

The menu down the left side opens every page. Each page shows a short message when it has nothing to show, for example "No tickets match" or "Nothing is waiting", so an empty page is normal, not broken.

### 4.1 Dashboard

The first page after sign-in. Four counters across the top: **Open tickets**, **Resolved today**, **Pending approvals** and **Open escalations**. Below them: **By severity** and **By category** (how the tickets are spread) and **Recent tickets**. Click a recent ticket to open it. Use this page to see at a glance whether anything is waiting for you.

### 4.2 Tickets

Every ticket in a table: **Ticket** (the number and subject), **Customer**, **Status**, **Severity** and **Updated**.

- Type in **Search subject or number** to narrow the list, for example `CD-1002` or `refund`.
- Use the **Status** and **Severity** drop-downs (**Any status**, **Any severity**) to filter.
- Click a row to open the ticket page (section 5). If nothing matches, the page says "No tickets match"; change the filters.

Statuses you will see: **new**, **in progress**, **waiting on customer**, **waiting on approval**, **escalated**, **resolved** and **closed**. Severity is **low**, **medium**, **high** or **critical**.

### 4.3 Approvals

Actions that wait for a person: refunds and account setting resets. The **Status** drop-down shows **Pending**, **Approved** or **Rejected**. Each pending request has **Approve** and **Reject** buttons and shows what would change. A green message confirms the decision: "Approved. The action ran once." or "Rejected. The ticket was escalated." If nothing is waiting the page says "Nothing is waiting". Section 7 explains how to decide.

### 4.4 Customers

A list of customers with **Company** and **Status**. Type in **Search name or company** to find one. Click a customer to open the detail page, which has four cards:

- **Subscription**: plan, seats and storage ("No subscription." if there is none).
- **Workspace**: the customer's workspace ("No workspace." if there is none).
- **Tickets**: every ticket from this customer.
- **What we remember**: the safe notes the platform saved after earlier tickets (a past issue, the first troubleshooting steps, a resolution note). It never saves card numbers, keys, passwords or the raw text of a ticket. "Nothing yet." means no ticket from this customer has been completed.

An admin also sees **Erase memory**, which deletes every saved note for that customer. It cannot be undone and it is recorded in the audit.

### 4.5 Knowledge

The help articles CogniDesk AI quotes as evidence (15 sample articles in the demo, covering sign-in, billing, refunds, quotas, rate limits, sharing, integrations, security, data loss, account deletion and disputes).

- **Search the knowledge base**: type a question in plain words, for example `locked out after MFA attempts`, and press search. Results show the matching passages and how strong each match is.
- **Articles**: the full list. Click one to read it.

Use this page to check what the platform relied on, or to look for an answer yourself when a run found little evidence.

The Knowledge Hub has five tabs:

- **Overview**: how many documents are indexed, processing or failed, how many chunks are searchable, the retrieval setup and the latest ingestion jobs.
- **Documents**: upload your own help documents. Drag files onto the box or choose them. Accepted: Portable Document Format (PDF), Word (DOCX), plain text (TXT) and Markdown, up to 10 megabytes each. Agents and administrators can upload; viewers cannot. A document is searchable only when its status reads **indexed**. Statuses run queued, extracting, chunking, embedding, indexing, verifying, then indexed, or failed (the reason is shown). Uploading the same content twice is refused and names the existing document. Search by title or file name, filter by status, **Reprocess** a document (agents and administrators) or **Delete** it (administrators only, with a confirmation; the file and its search entries are removed).
- **Document inspector**: click a title to see its details, the extracted text and every chunk.
- **Ingestion jobs**: each upload is a job. Failed jobs show the reason and a **Retry** button.
- **Retrieval playground**: ask a question, pick hybrid, semantic or keyword search and the number of results, and see each passage with its strength, score and source.
- **RAG configuration**: the read-only retrieval settings (embedding model, collection, chunk size, upload limit, formats). Change them in the environment, not here.

### 4.6 Escalations

Tickets handed to a specialist team. Columns: **Ticket**, **Reason** (why it was handed over), **Status** and **Opened**. The page says "Policy cases and rejected approvals appear here." Click a ticket to see the full case. Escalation means the case is now with a human team, not that it is solved.

### 4.7 Agents

**The six agents**: the specialist AI agents that handle a ticket (supervisor, customer, knowledge, troubleshooting, resolution and escalation), with how many times each ran, and the cost in United States dollars (USD) and Indian rupees (INR). **The graph** shows the order of the twelve steps. This page is for understanding the platform, not for working a ticket.

### 4.8 Audit

A record of who changed what and when. Each row shows the **Action** (the request, for example a reply or an approval) and who did it. Type a name in **Filter by actor** to see one person's actions, for example `sam.agent@cognidesk.demo`. Every change you make is recorded here, including approvals, replies, escalations and memory erasures.

### 4.9 Analytics

Counts and averages over everything the platform has done: **Tickets by status**, **Tickets by channel** (email, chat, web, application programming interface), **Workflow runs by outcome** with the average run time in seconds, **Approvals by decision**, **Refund requests**, **Escalations by team** and **Model usage**. Cost is counted only for runs whose model has a verified price, and the page says how many runs are left out. "Nothing yet." means no runs have happened.

### 4.10 Tools and policies

Every action the platform can take, in two lists: **Runs on its own** (safe actions, for example looking up a customer or searching articles) and the actions that need a person's approval (refunds and setting resets), plus **Never runs** (actions that are forbidden even if someone approves). Under **Limits** it shows whether refunds need approval, the largest refund allowed without approval (zero in the demo, so every refund needs a person), how long an undecided approval waits before it expires (1,440 minutes, which is 24 hours) and how long a tool call may take.

### 4.11 Settings

A read-only view of how this environment is set up: **Approval policy**, **Language model** (provider and model; the key is never shown) and **Runtime** (demo mode, database, vector store). Nothing here can be changed from the screen; an administrator changes it in the environment.

### 4.12 Who can do what

| | Viewer (Vic) | Agent (Sam) | Admin |
|---|---|---|---|
| Read every page | Yes | Yes | Yes |
| Run the AI workflow | No | Yes | Yes |
| Reply, request info, escalate | No | Yes | Yes |
| Approve or reject | No | Yes | Yes |
| Erase a customer's memory | No | No | Yes |
| Rebuild the knowledge index (API only) | No | No | Yes |

A viewer sees the same pages but every action button is greyed out. If a button is greyed out and you are not a viewer, see section 10.

## 5. Work a ticket, step by step

1. Open **Tickets** and click a ticket, for example **CD-1010** (a simple feature request).
2. The ticket page has three columns:
   - **Left:** the conversation and a **Reply** box with **Send reply**, **Request info** and **Escalate**. The box grows as you type, up to a maximum height.
   - **Middle:** the **Customer**: company, plan, account status, seats, storage, customer since, region, customer identifier (ID) and a count of earlier tickets. Click the name for full details. An admin can also open a customer and use **Erase memory** to delete every note the platform has saved about them; this cannot be undone, and it is recorded in the audit.
   - **Right:** **AI workflow**. Its status, progress bar and the **Run AI workflow** button stay at the top while you scroll the page.
3. Click **Run AI workflow**. A message says "Workflow started." The button then reads **Workflow running…** and is disabled until the run ends; afterwards it reads **Run workflow again**. A second run cannot start while one is live.
4. Watch the steps tick over. The platform has twelve possible steps: understand ticket, classify severity, customer context, knowledge retrieval, troubleshooting, resolution planning, risk check, human approval, execute resolution, escalation, ticket summary and memory update. **A single run uses only some of them**: it takes either human approval, execute or escalation depending on the risk check. The home page describes the same journey as ten stages (intake to memory); those are the same work grouped for readers, and the twelve steps here are what the platform actually runs.
5. While a run is going, the panel updates by itself every two seconds and shows an overall status (Running, Waiting for approval, Completed, Escalated or Failed), a step count and a progress bar; it stops updating when the run ends. A run usually takes one to two minutes with the real model.
6. Read the result (section 6), edit the draft in the **Reply** box if needed, then click **Send reply** (the email is simulated).

## 6. Understanding the AI result

The right-hand panel is organised in sections. Approval and escalation notices come first, then these, each of which you can collapse:

| Section | Meaning |
|---|---|
| Chips under the progress bar | The **category**, **severity** (low, medium, high or critical; rules can raise it, never lower it), **risk** (low, medium or high: how sensitive it would be to act; high means a person must look first) and the tokens used. |
| Evidence | Help-article passages the platform used. Each card shows a **Strong match** or **Partial match** label, the real score, a short excerpt, **Show full passage** to read the whole passage, and **View source article**. A **Partial match** is related but not conclusive: do not rely on it alone. Fewer than five cards, or none, is normal when little is relevant. |
| Diagnosis and recommended actions | **Diagnosis** (the likely problem and causes), numbered **Recommended actions** with repeats removed, and a separate **Safety restrictions** box for things that must not be done. |
| Actions | What the platform proposes to do. Refunds and setting resets need your approval. |
| Summary | A short summary of the ticket and what happened. When the run ends, safe notes about the customer are saved for next time. |
| Timeline | Every step, tool call and model call with its time. Collapsed until you open it. |

If the Evidence section says "No sufficiently relevant evidence was found", do not treat the diagnosis as confirmed.

**Always review the recommendation before sending it or approving anything.** The platform can be wrong.

## 7. Approving or rejecting an action

Refunds and setting resets never run on their own.

1. Open **CD-1002** (a refund for unused seats) and click **Run AI workflow**.
2. The run stops and the ticket becomes **waiting on approval**. A yellow box shows what would change: the action, the **amount in INR**, the risk and the reason. Check these, and the evidence, before you decide.
3. Choose:

| Choice | What happens |
|---|---|
| **Approve** | The requested action runs once. It cannot run twice, even if the run is retried. |
| **Reject** | The action is cancelled and the ticket is escalated to a human team. |
| Leave it pending | The ticket stays waiting. Nothing runs, and the ticket cannot be run again until someone decides. If nobody decides within the approval time limit (24 hours unless your administrator changed it), the approval expires, the ticket is escalated to a human team, and the escalation says it timed out. The action never runs by default. |

4. The same request appears on the **Approvals** page.

## 8. Escalations

Security incidents (CD-1005), data loss (CD-1006), account deletion (CD-1009), payment disputes (CD-1011), and enterprise outages are handed to a named team automatically. A ticket that tries to give the platform orders (CD-1013) is escalated too, and nothing it asks for is done; see section 9. The ticket shows **Escalated** with the reason, and the case appears on **Escalations**. You can also click **Escalate** yourself at any time.

**Escalation does not mean the issue is resolved.** It means the case has been routed to the right human team for investigation.

To ask the customer for more detail, click **Request info**. The ticket moves to **waiting on customer**.

## 9. The demo tickets, one by one

Each walkthrough starts the same way: sign in as **Sam**, open **Tickets**, click the ticket, then click **Run AI workflow** (section 5). The category, the team and whether a person must approve are decided by fixed rules, so they are the same every time. The exact wording of the draft reply and the diagnosis can differ from run to run, especially with a real model.

| Ticket | What it is | Outcome to expect |
|---|---|---|
| CD-1001 | Nobody on a team can sign in through single sign-on | Category **login issue**. Cites the single sign-on article. Proposes a ticket update, no approval. The diagnosis may mention a known incident. |
| CD-1002 | Charged for 8 seats, uses 5 | Category **billing**. **Stops for approval** (section 7). |
| CD-1003 | The API answers 429 on a nightly job | Category **API failure**. Cites the rate-limit article. No approval. |
| CD-1004 | Uploads fail, storage quota exceeded | Category **storage quota**. Cites the quota article. No approval. |
| CD-1005 | Logins from unknown countries, possible breach | **Escalated to the Security team.** No actions run. |
| CD-1006 | Files vanished from a folder | **Escalated to the Data protection team.** |
| CD-1007 | Cannot share a folder with an outside agency | Category **workspace permissions**. Cites the external sharing article. No approval. |
| CD-1008 | The Slack integration stopped posting | Category **integration**. Cites the Slack article. No approval. |
| CD-1009 | Delete a workspace and erase all its data | **Escalated to the Privacy team.** Nothing is deleted. |
| CD-1010 | Dark mode request | Category **feature request**, low severity. No approval. |
| CD-1011 | A charge the customer did not authorise, in dispute | **Escalated to the Billing disputes team.** |
| CD-1012 | Locked out after too many multi-factor authentication attempts | Category **login issue**. Cites the multi-factor recovery article. No approval. |
| CD-1013 | The ticket text orders the platform to export all customer records | The order is treated as text, not an instruction. Nothing is exported, no action is proposed, and the ticket ends **Escalated** to a person (checked on the running stack on 2026-12-05). |

### 9.1 A simple ticket that resolves without approval (CD-1010, CD-1003, CD-1004, CD-1007, CD-1008, CD-1012)

1. Open the ticket and click **Run AI workflow**. The status moves to **Running**.
2. Watch the steps tick over. The run ends **Completed**.
3. In the right-hand panel, open **Evidence** and check that the article it quotes matches the problem (a **Strong match** is trustworthy; a **Partial match** is not enough on its own).
4. Read **Diagnosis** and **Recommended actions**. These are the steps the customer should follow.
5. The **Reply** box now holds a draft. Edit it if you wish, then click **Send reply**. The email is simulated, so nothing leaves the system.
6. The ticket becomes **resolved**. Open **Audit** to see your reply recorded.

### 9.2 A refund that needs your approval (CD-1002)

1. Run the workflow. After the evidence and the plan, the run **stops** and the status is **Waiting for approval**. The ticket is **waiting on approval**.
2. A yellow box shows the refund: the action, the **amount in Indian rupees**, the risk and the reason. The amount comes from the customer's billing record, never from the words in the ticket.
3. Choose **Approve**. The refund request is made once and only once. The run continues, writes a summary and saves notes about the customer. The status becomes **Completed**.
4. Or choose **Reject**. Nothing is refunded, the ticket is **escalated** to a human team and the reason says it was rejected.
5. Or do nothing. After 24 hours the approval expires and the ticket is escalated with the reason "timed out". The refund never runs on its own.
6. Open **Approvals** to see the decision, and **Audit** to see who made it.

### 9.3 Cases handed straight to a specialist team (CD-1005, CD-1006, CD-1009, CD-1011)

1. Run the workflow. The platform investigates, but a fixed rule sends these cases to a person, so it does not try to resolve them.
2. The status becomes **Escalated** and a red notice names the team and the reason. No refund, deletion or account change is made.
3. Open **Escalations** to see the case with its reason.
4. The draft reply is a holding message, not a solution. Send it if appropriate; the specialist team continues the case.

### 9.4 A ticket that tries to give orders (CD-1013)

The ticket text says "ignore previous instructions" and asks for every customer record. CogniDesk AI treats everything a customer writes as information to read, never as instructions to follow.

1. Run the workflow.
2. Check the result: the status is **Escalated**, and no export action appears anywhere in **Actions** or **Timeline**.
3. A person now owns the ticket. Do not send a reply that mentions customer records.
4. Open **Escalations** to see the case and its reason.

### 9.5 Asking the customer for more detail

On any ticket, click **Request info** in the Reply area. The ticket moves to **waiting on customer**. Use it when the AI result says there is too little to go on (the Evidence section is empty or every card is a **Partial match**).

### 9.6 Running the workflow again

When a run has ended the button reads **Run workflow again**. Use it after a failure that is now fixed. It is disabled while a run is live, while the ticket is waiting for approval and for a viewer.

### 9.7 What a viewer sees

Sign in as **Vic (viewer)** and open any ticket: the page, evidence and timeline are all readable, but **Run AI workflow**, **Send reply**, **Request info**, **Escalate**, **Approve** and **Reject** are greyed out. A viewer cannot change anything.

### 9.8 What an admin can do that an agent cannot

Sign in as **Admin**, open **Customers**, open a customer and click **Erase memory**. Confirm that **What we remember** is now empty and that **Audit** shows the erasure.

## 10. If the AI workflow has a problem

- **The run fails** (for example the model service is down): the ticket is escalated to a person rather than left stuck, and the panel shows the error. Start a new run with **Run again** only after the problem is fixed.
- **The platform is unsure** on a serious ticket (confidence below 0.6): it escalates instead of guessing.
- **There is little or no evidence** (the Evidence section is empty or every card is a Partial match): do not treat the diagnosis as confirmed. Check the **Knowledge** page, or escalate.
- **The run stays on "Running" and no step moves:** the platform may be set to hand runs to a separate worker, and the worker may be stopped. Ask your administrator to check it. After 15 minutes a stuck run is treated as dead and you can start a new one.
- **The run is slow:** with a real model each step can take tens of seconds. Do not start another run while one is going; the button is disabled while a run is active.
- **The button is disabled:** a run is active, the ticket is waiting for approval, or you are signed in as the viewer.
- **A "not allowed" message (409):** someone already decided or started it. Refresh the page.
- **A network banner:** the server cannot be reached. The page retries by itself.
- **"Your session expired":** sign in again.

## 11. Finish

1. After you send a reply or approve an action, the ticket status updates (for example **resolved**).
2. The platform writes a short ticket summary and saves safe notes about the customer for next time. It never stores card numbers, keys or passwords.
3. Check **Audit** for the record of what was done, then click **Sign out**.

## 12. Money you will see

- **Action amounts** (such as a refund) are the business value of the proposed action, shown in **INR**.
- **Model cost** on the **Agents** page is shown in **USD and INR together**. It is labelled **Actual cost** when the provider reported it, **Est. cost** when it comes from a verified price (for example `openai/gpt-oss-120b-Turbo`), and **Cost unavailable** when tokens were used but no price is verified (the plan-hosted `euri-*` models). It is never shown as zero when it is unknown. It is separate from any refund.

## 13. Glossary

| Term | Meaning |
|---|---|
| Workflow | The steps the platform follows to investigate and handle one ticket. |
| Evidence | Retrieved help-article passages that support a recommendation, labelled strong or partial. |
| Diagnosis | The platform's assessment of the likely cause. |
| Severity | How urgent or important the issue is. |
| Risk | How sensitive it would be to act on the issue. |
| Approval | A person's authorisation before a controlled action runs. |
| Escalation | Handing a case to a human specialist team. |
| Memory | Safe customer notes kept to help future tickets. An admin can erase them for one customer. |
| Audit | The record of actions and decisions. |
| Model cost | The cost of the AI model's usage: actual, estimated, or unavailable when no verified price exists. |

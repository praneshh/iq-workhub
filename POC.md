# IQ WorkHub: coordinated manual delivery

WorkHub gives a developer one place to check ownership, compare GitLab branches and record which release package QA approved. It follows the team's existing C#/.NET Framework workflow. It does not copy files, access UAT or production, execute scripts, or require CI/CD.

## Why this is useful

Today, ownership is maintained in a spreadsheet while code changes live on GitLab branches and approvals live in Jira or CSM. A developer can miss a colleague's change before manually replacing shared files. WorkHub brings coordination evidence together so the team can discuss overlaps before a replacement happens.

The prototype can reduce missed coordination. It cannot stop a person from copying a file outside WorkHub, determine who has unpushed local changes, or prove that a server contains the expected package.

## The workflow from the beginning

A ticket describes the requested change. A branch is a separate line of code changes. A commit identifies an exact saved version of that code. A release package is the set of files a developer intends to copy. QA approves that specific version and package. CAB approval is recorded before production tracking starts.

```mermaid
flowchart TD
 A[Jira or CSM change] --> B[Check and reserve client / component]
 B --> C[Develop on a GitLab branch]
 C --> D[Compare selected branches for overlapping paths]
 D --> E[Coordinate with other developers]
 E --> F[Register commit, package and file manifest]
 F --> G[In UAT: team manually copies and tests]
 G --> H[QA Completed: record evidence]
 H --> I[Waiting for CAB Approval]
 I --> J[CAB Approved]
 J --> K[Prod in Progress]
 K --> L[Three manual server confirmations]
 L --> M[Released to Prod]
```

## 1. Shared ownership reservations

Open Ownership sheet to access delivery coordination. Use a consistent key such as Demo Client / SP. Enter your name and ticket, then reserve the component. The backend rejects a second active reservation for the same normalized key. Reservations expire after two hours and can be extended. Change Guard provides release controls.

All clients connected to the same backend read the same SQLite records. The interface refreshes every 15 seconds. Separate installations on separate laptops do not synchronize. This prototype is demonstrated locally, including in two browser tabs. An actual shared deployment requires a common hosted backend with authenticated users and role-based approval controls; those are not implemented here.

Benefit: the team can see a recorded owner and start a discussion before editing. A missing reservation means no active owner is recorded, not that nobody is working.

## 2. GitLab branch overlap detection

Choose an allowed GitLab project, a base branch (usually master) and two to eight change branches. The service resolves each branch to a commit and compares its changes against the same fixed base commit. It intersects old and new file paths, so a renamed file can still trigger a warning. No merge request is required.

```mermaid
flowchart LR
 A[Base commit] --> B[Changes in branch A]
 A --> C[Changes in branch B]
 B --> D[Intersect changed paths]
 C --> D
 D --> E[Shared paths: coordinate]
 D --> F[No returned shared paths: limited evidence]
```

Benefit: two different tickets can reveal a shared source file before either change is deployed. Shared paths do not necessarily mean a Git merge conflict. Different source files can also compile into the same DLL, so path checks do not detect every deployment conflict. The UI reports incomplete diff flags and the check time. Only explicitly selected branches are examined. The last commit author is evidence about that commit, not proof of current ownership.

## 3. QA-approved release records

Register the resource, ticket, owner, repository, branch, full 40-character commit, package identifier and manifest of files. This record is immutable: changed files or a new package require a new record and fresh approvals. Package identity is entered by the developer; WorkHub does not hash or inspect build artifacts.

The API enforces In Dev → In UAT → QA Completed → Waiting for CAB Approval → CAB Approved → Prod in Progress → Released to Prod. Each action records a name, evidence reference and timestamp. QA approval captures the commit and package. A production server confirmation must match those approved values. Only after three distinct server confirmations does the record become Released to Prod. Stale edits are rejected rather than overwriting a newer record.

Benefit: reviewers can see exactly what was approved, who recorded each action and which server confirmations remain. Confirmations report what a person says they did. They do not verify actual server contents. SQL/Oracle execution tracking and rollback execution are outside this implementation.

## The assistant

The assistant now answers ownership, release readiness and CAB questions from stored WorkHub records. Try “Show all release records”, “Show ownership reservations”, “Show CAB status” and “Can I proceed with deployment?”. Answers include record IDs, package and commit details, timestamps and the number of manual confirmations. A specific resource or ticket can narrow the question.

Jira, CSM and GitLab questions continue through the existing configured connectors. Workspace answers use deterministic matching and summaries; an LLM is not needed. An approved optional LLM can summarize connector results, but the new workspace responses do not use it. This is limited intent matching, not unrestricted conversational intelligence or autonomous approval. It does not automatically run branch comparisons from a question; use the branch comparison form.

## Connection and hosting requirements

Use existing authorized credentials on the corporate laptop. Set Jira, CSM and GitLab connection values in the ignored .env file following README.md. GitLab overlap checks require GITLAB_API_URL, GITLAB_TOKEN and GITLAB_REPOS. CSM currently means ServiceNow; another CSM product needs an adapter. No LLM model or model key is necessary for this demonstration.

The two local databases are workhub.sqlite for reservations and delivery.sqlite for releases. They are excluded from Git. Keep the app on localhost for the current demonstration because identity and permissions are not enforced. For a shared deployment, the team needs a hosted service, sign-in, approval roles and backups. Entered actor names and evidence references are not independently authenticated or checked by the prototype.

## Demonstration script

1. Open two tabs connected to the same service. Reserve Demo Client / SP in one tab. Refresh the second tab and attempt the same reservation; it must be rejected.
2. With an authorized GitLab connection, select two known branches with a shared changed path. Confirm the warning against GitLab. Then test branches without a shared path.
3. Create a fictional release record using a 40-character hexadecimal commit and a unique package identifier. Review the manifest.
4. Enter an actor and evidence reference. Advance through UAT, QA and CAB. The UI offers the next permitted action only; the API also rejects skipped stages.
5. Start production tracking and confirm server 1, then server 2. The record must stay Prod in Progress. Confirm server 3; it must become Released to Prod.
6. Ask the assistant for release records and verify its response against the timeline. Test an unknown resource; it must disclose missing evidence.

## Evidence of implementation and remaining validation

Automated tests cover reservation concurrency and expiry, approval ordering, stale-write rejection, package mismatches, three-server completion, renamed-file overlaps, incomplete diff warnings, repository scoping and assistant source references. Frontend build validation checks TypeScript and bundling. Live corporate connector behavior still needs testing from the corporate network with permitted projects.

Measure the time needed to find an owner, useful overlap warnings versus false positives, incomplete server confirmations and whether every QA-approved change has a recorded package. Compare these with the current spreadsheet process; no improvement percentage is claimed before measurement.

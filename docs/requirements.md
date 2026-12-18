# Requirements Specification
**Campus Resource Reservation System (CRRS)** | Aysel Yusifova | M666i5 | Software Engineering Project 1

## Introduction and scope
A university department needs a lightweight local tool to coordinate time-based reservations of individual rooms and equipment. The core manages a resource catalog, availability, reservation requests, staff decisions, cancellations and reservation visibility. The focus is predictable rules, persistence and verifiable engineering, not a production portal.

## Stakeholders
- Borrowers (students and staff): discover free resources, request and cancel their own reservations, see decisions.
- Resource coordinator: maintain the catalog, review pending requests, inspect all reservations.
- Department manager: wants consistent allocations, low operational overhead and traceable decisions.
- Local operator: installs the prototype, initializes demo accounts, protects the database file.
- Instructor: reviews requirements, models, tests and change history.

## Functional requirements and acceptance criteria
| ID | MoSCoW | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-01 | Must | Authenticate each normal CLI operation using username/password; enforce role permissions. | Valid credentials identify a borrower or coordinator; wrong credentials return a generic error; borrower cannot add resources or review requests. |
| FR-02 | Must | Coordinator can register a distinct room or equipment resource. | Trim name; length 1–80; type ROOM or EQUIPMENT; duplicate name (case-insensitive) or invalid input rejected without insertion. |
| FR-03 | Must | Both roles can search resources available for a requested interval. | Accept canonical UTC timestamps, strictly future start, duration 30–480 minutes inclusive; list resources not overlapping APPROVED reservations. Exact touching ends are allowed. |
| FR-04 | Must | Borrower can create a reservation request on an existing available resource. | Valid request becomes PENDING; conflicting approved reservation, unknown resource, invalid interval or wrong role is rejected. Overlapping PENDING requests may coexist awaiting a decision. |
| FR-05 | Must | Coordinator can approve or reject a future PENDING request. | APPROVED only if no approved overlap; REJECTED otherwise by explicit reject action; conflicts and invalid states do not modify data. Approval check and write are atomic. |
| FR-06 | Must | Borrower can cancel their own future PENDING or APPROVED reservation. | Cancellation sets CANCELLED; terminal, started, unknown or other-owner reservations cannot be cancelled. Approved cancellation releases availability. |
| FR-07 | Must | Both roles can list reservations, scoped to their rights. | Borrower sees only own rows; coordinator sees all; status, resource, start/end and decision note (if any) are visible. |
| FR-08 | Must | Rejection must record a nonblank reason of 1–200 characters after trimming (CR-01). | Reject with 1 or 200 characters succeeds; empty, whitespace-only or 201 characters fails; note persists and is visible. Approve does not accept a note. |
| FR-09 | Should | Track checkout, return and damage. | Specified extension: record actual issue/return and damage evidence; not implemented. |
| FR-10 | Could | Offer automated waitlist and email reminders. | Specified extension: waitlist notification after availability changes; not implemented. |
| FR-11 | Won't | Handle fines, payments, university SSO or a public web deployment in this release. | Explicitly outside prototype scope. |

## Non-functional requirements
| ID | MoSCoW | Requirement and measurable acceptance criteria |
|---|---|---|
| NFR-01 | Must | Availability query under 1 second for 500 resources and 1,000 synthetic approved reservations on the test machine; measure elapsed time after fixture creation. |
| NFR-02 | Must | Store no plaintext passwords: unique random 16-byte salt and PBKDF2-HMAC-SHA256 (600,000 iterations, 32-byte digest); verify correct/incorrect credentials and two different salts. |
| NFR-03 | Must | Integrity: when two concurrent coordinator sessions approve overlapping pending requests concurrently, exactly one approval succeeds; the other fails without state change. |
| NFR-04 | Must | Persistence: a saved resource, reservation, status and rejection note survive closing/reopening the SQLite database. |
| NFR-05 | Must | Usability: normal validation or permission failures produce a readable ERROR line and nonzero exit (2) with no traceback; successful commands exit 0. |
| NFR-06 | Must | Privacy: borrower list returns zero other-borrower rows and borrower cannot cancel another owner's reservation; no personal details beyond account names. |

## Assumptions and constraints
- Single university department, indivisible resources, UTC timestamps at minute precision (YYYY-MM-DDTHH:MMZ); time interval is half-open [start,end), so consecutive bookings can touch.
- Requests are prospective, min 30 minutes and max 8 hours. No recurring bookings or priority classes in the core.
- Pending requests do not hold a resource, because coordination happens on approval; staff should review quickly.
- A rejected or cancelled reservation remains as history; no automatic expiration job. Approval/rejection/cancellation must happen before start.
- The CLI trusts the local operating-system account and DB file permissions. Demo accounts are not production credentials; no network exposure, rate limiting, SSO, backup schedule or encryption at rest.
- SQLite is sufficient for a local prototype; serialized writes prevent conflicting approvals. Real deployment would need identity integration, resource-level rules, accessibility and load testing.
- Open issues: institutional hours and holidays, approval SLA, privacy/retention policy, and damage/fine policies require stakeholder validation. Requirements are derived from brief and desk research, not interviews.

## Appendix: analysis of existing systems
### Springshare LibCal - Library of Things Lending
Official product page describes reservable equipment collections, configurable booking/duration rules, optional staff mediation, and inventory administration [1]. Adapted ideas: a resource catalog (FR-02), constrained duration (FR-03/04), and coordinator approval/rejection (FR-05). For a small local prototype, leave fines, overdues and inventory quantities out of scope (FR-09/11).
### Booked Scheduler
Official availability and approval guides describe time-based resource lookup and resource-specific approval workflows [2,3]. Adapted ideas: interval search (FR-03), clear pending status, transactional review (FR-04/05) and role-based visibility. Unlike configurable enterprise booking, the core makes approval mandatory for every resource and excludes alerts/quotas for now.
### Sources
[1] Springshare, Library of Things Lending: https://www.springshare.com/libcal/library-of-things-lending
[2] Booked, Approving Reservations: https://www.bookedscheduler.com/help/guides/approving-reservations/
[3] Booked, Viewing Reservations and Availability: https://www.bookedscheduler.com/help/booking/availability/

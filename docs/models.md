# Analysis & Design Models
Campus Resource Reservation System • Aysel Yusifova • M666i5

## Model catalogue
| ID | Model | Design decision |
|---|---|---|
| M01 | Use case diagram: use_cases.png | Separate borrower/coordinator responsibilities. Authentication is a precondition to every normal command. |
| M02 | Domain model: domain.png | Reservations connect exactly one borrower to exactly one resource; time and lifecycle are reservation concepts. |
| M03 | State machine: state_machine.png | Pending is the initial persisted state; review and cancellation are explicitly guarded. Rejected and cancelled are terminal. |
| M04 | Conceptual ERD: erd_concept.png | A user and resource can each have many reservations; one related row is mandatory for each booking. |
| M05 | Logical ERD: erd_logical.png | Foreign keys enforce existence; unique names and controlled statuses constrain data. CR-01 adds nullable decision_note. |
| M06 | Design class diagram: design_classes.png | Service Layer owns business rules and Database Gateway owns connection/transaction mechanics; CLI is a boundary. |
| M07 | Architecture: architecture.png | Three local layers isolate commands, rules and persistence; SQLite removes server deployment overhead. |
| M08–M14 | Sequence diagrams seq01.png–seq07.png | Every use case appears in a message sequence; UC-01 and UC-05 have alternate/error paths. |

## UC-01 Authenticate (FR-01, NFR-02)
Actors: borrower, coordinator. Preconditions: local demo DB initialized; actor has username/password.
Main flow: 1. Actor enters username and password. 2. CLI calls authenticate. 3. Service retrieves matching account and compares PBKDF2 digest. 4. Service creates Principal with id, username, role. 5. CLI dispatches requested action.
Alternatives: unknown account or mismatched password -> generic ERROR and exit code 2; no normal operation is performed. Postconditions: authenticated actor for one command; passwords are not returned or stored as plaintext.

## UC-02 Register resource (FR-02)
Actor: coordinator. Preconditions: authenticated coordinator.
Main flow: 1. Supply name and ROOM/EQUIPMENT. 2. Service trims and validates input. 3. Gateway opens write transaction and inserts row. 4. Commit and return resource ID.
Alternatives: wrong role, blank/long name, unknown kind or case-insensitive duplicate -> ERROR; no new resource. Postconditions: unique resource appears in catalog.

## UC-03 Search availability (FR-03, NFR-01)
Actors: borrower, coordinator. Preconditions: authenticated.
Main flow: 1. Supply canonical UTC start/end. 2. Validate future start and inclusive duration 30–480 minutes. 3. Query resources without overlapping APPROVED records. 4. Return available rows ordered by ID.
Alternatives: malformed/reversed/past or out-of-range interval -> ERROR; empty result is successful. PENDING requests do not block availability; touching intervals are allowed. Postconditions: no data written.

## UC-04 Request reservation (FR-04)
Actor: borrower. Preconditions: authenticated borrower, resource exists, valid future interval.
Main flow: 1. Enter resource ID/start/end. 2. Service validates role, interval, resource and current approved overlap inside write transaction. 3. Insert PENDING record linked to borrower. 4. Commit; show ID/status.
Alternatives: resource absent, invalid interval or approved conflict -> ERROR; rollback. PENDING overlap is allowed; approval rechecks. Postconditions: one PENDING record exists; not yet a confirmed booking.

## UC-05 Review request (FR-05/08, NFR-03)
Actor: coordinator. Preconditions: authenticated coordinator; target is future PENDING.
Main flow: 1. Coordinator selects ID and approve/reject. 2. If reject, provide trimmed 1–200 char reason; approve accepts no note. 3. Open serialized write transaction; read current row. 4. Approval rechecks overlap; if clear change status to APPROVED. Rejection sets REJECTED with reason. 5. Commit and return new status.
Alternatives: wrong role, missing/started/terminal request, invalid reason or approval conflict -> ERROR; rollback, row unchanged. Concurrent overlapping approvals serialize; only one succeeds. Postconditions: APPROVED blocks availability; REJECTED retains reason and does not block.

## UC-06 Cancel reservation (FR-06, NFR-06)
Actor: borrower. Preconditions: authenticated borrower; owner of future PENDING or APPROVED record.
Main flow: 1. Provide reservation ID. 2. Read under write transaction. 3. Validate ownership, status and future start. 4. Set CANCELLED; commit. 5. Show status.
Alternatives: other owner, started, missing or terminal -> ERROR; rollback. Postconditions: CANCELLED row retained; if previously approved, interval becomes available.

## UC-07 List reservations (FR-07, NFR-04/06)
Actors: borrower, coordinator. Preconditions: authenticated.
Main flow: 1. Request list. 2. Service joins reservations, resources and users. 3. Filter borrower by own id; coordinator sees all. 4. Return ID, resource, borrower, interval, status and decision_note ordered by ID.
Alternatives: no records -> empty list; unauthenticated command stops at UC-01. Postconditions: no data changed; permitted records only.

## Normalization and design justification
1NF: each attribute contains one scalar value; no repeating booking slots or lists. 2NF: each relation has a single-column primary key, so no partial-key dependency. 3NF: username and role belong to users; resource name/type belong to resources; date interval/status/note belong to a reservation. No non-key attribute depends on a different non-key attribute in its own relation. Foreign keys replace copied user/resource descriptors. No denormalization; joined labels are computed in read queries. Unique username/name are candidate keys; indexes are physical access paths, not duplicated business attributes.
Decision_note is nullable because pending/approved/cancelled rows need no rejection rationale and legacy rejected rows may have no note. The application enforces CR-01 for new rejection decisions; migration is additive.
Concurrency: BEGIN IMMEDIATE serializes SQLite approval writes; approval performs the conflicting reservation lookup and status update in the same transaction. Half-open intervals use existing.start < new.end AND existing.end > new.start. No separate lock server is needed for the prototype.
Design mappings: User, Resource and Reservation are conceptual entities implemented as normalized records, not Python business object subclasses. Principal is the authenticated identity value object. RuleError represents expected domain failures. Service Layer and Data Access Gateway are the marked design patterns; no unsupported claim of a full ORM or microservices.

# Test Plan and Test Report
Campus Resource Reservation System • Aysel Yusifova • M666i5

## Strategy
Scope: all Must requirements and CR-01. Unit-level tests target parsing, duration, role and hashing rules; integration tests use real isolated SQLite databases and the service; system tests exercise actual CLI commands with subprocess plus in-process CLI checks. A synthetic benchmark verifies availability latency on 500 resources / 1,000 approved reservations, and a two-thread test checks serialized conflicting approvals.
Test techniques: equivalence partitioning (valid/invalid classes), boundary value analysis (30/480 minutes, 1/80 name length, 1/200 reason characters, touching intervals), decision table (role/state/conflict/reason combinations), state transition testing (PENDING→APPROVED/REJECTED/CANCELLED; APPROVED→CANCELLED; terminal/started blocked), and use-case-based system tests.
Tools: Python unittest, SQLite, coverage.py branch mode, isolated temp DBs, deterministic UTC clock for service tests, synthetic credentials. No real institutional data is needed.
Entry criteria: final Must requirements and acceptance criteria defined; schema initializes; isolated synthetic demo data and deterministic test times available.
Exit criteria: all 30 expected test cases pass; every Must has at least one test; combined coverage target >=85%; no unresolved critical/high defects; benchmark <1 s; regression suite green after change and migration.
Risks / exclusions: no production identity service, GUI, high-volume distributed load, backup recovery drill or external security assessment. Local benchmark is not a production SLA. Coverage cannot establish absence of defects or correctness of untested paths.
## Approval decision table (FR-05/08, NFR-03)
| Role | State / time | Decision | Approved overlap | Reason | Result |
|---|---|---|---|---|---|
| Coordinator | Future pending | Approve | No | None | APPROVED |
| Coordinator | Future pending | Approve | Yes | None | Error; stays pending |
| Coordinator | Future pending | Reject | Irrelevant | Valid (1–200) | REJECTED |
| Coordinator | Future pending | Reject | Irrelevant | Missing/invalid | Error; stays pending |
| Coordinator | Future pending | Approve | No | Supplied | Error; stays pending |
| Borrower | Any | Either | Any | Any | Permission denied |
| Coordinator | Started or nonpending | Either | Any | Valid for decision | Error; unchanged |
## Defect log
| ID | Severity | Description and detection | Resolution | Verification |
|---|---|---|---|---|
| DEF-01 | Low | Initial CLI argparse error displayed lowercase 'error:' rather than required ERROR prefix. Found by invalid kind smoke test. | FriendlyParser.error standardizes error output and exit status 2. Actual before/after output in docs/evidence. | T23 passed after fix. |
## Results
Actual execution records are in docs/evidence/test_run.txt, test_results.csv, coverage.txt, coverage.json and performance.json. The per-case results/expected outputs are maintained separately in test_cases.csv and summarized in the delivered PDF.

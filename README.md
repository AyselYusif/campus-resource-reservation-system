# Campus Resource Reservation System (CRRS)

**Software Engineering – Project Assessment 1**  
**Student:** Aysel Yusifova | **Group:** M666i5 | **Project:** Individual

A local command-line prototype for reserving university rooms and equipment, with SQLite persistence and role-based booking decisions. The design covers the requirements, UML/ER diagrams, implementation, automated testing, traceability, change control and Git process.

## Features
- Borrowers search available resources, request bookings, see their own reservations, and cancel future reservations.
- Coordinators register resources, review and list all bookings, and record rejection reasons.
- Approval is transactional: two overlapping requests cannot both become approved.
- Password hashing, input validation, persistent status history and privacy constraints.

## Requirements and setup
Python 3.10+ and Git. The application uses only Python's standard library (including SQLite). From the extracted repository root:

```sh
python -m src.cli --db campus.db init-demo
```

Demo credentials (synthetic, local only):

| User | Password | Role |
|---|---|---|
| student | demo-student | Borrower |
| staff | demo-staff | Borrower |
| coordinator | demo-coordinator | Resource coordinator |

Commands prompt for a password. Demo resources: ID 1 Room A101, ID 2 Laptop 01. Choose a future UTC slot; the following 2030 example is valid until that date.

```sh
python -m src.cli --db campus.db --user student available 2030-05-20T09:00Z 2030-05-20T10:00Z
python -m src.cli --db campus.db --user student request 1 2030-05-20T09:00Z 2030-05-20T10:00Z
python -m src.cli --db campus.db --user coordinator list
python -m src.cli --db campus.db --user coordinator review 1 approve
python -m src.cli --db campus.db --user student list
python -m src.cli --db campus.db --user student cancel 1
```

For a freshly created demo DB, the first request has ID 1; use the returned ID otherwise. To demonstrate rejection create a new pending request and call `review ID reject --reason "Maintenance"`. The CLI output is JSON or a readable ERROR with exit code 2. Do not use demo credentials on a production system.

## Run tests

```sh
python scripts/run_tests.py
```

Actual draft execution: 30 passed, 0 failed; line coverage 98.1%, branch coverage 89.1%, combined 96.0%. For optional branch coverage/diagram and PDF regeneration install development tools:

```sh
python -m pip install -r requirements-dev.txt
python -m coverage run --branch --source=src scripts/run_tests.py
python -m coverage report
python -m coverage json -o docs/evidence/coverage.json
```

Graphviz's `dot` executable and DejaVu Sans fonts are also required to regenerate diagrams/PDFs. Reports are included; regeneration is not needed to run the application. See `docs/evidence/` for actual execution records, including the benchmark and defect fix.

## Assessment deliverables (A–G)

| Deliverable | File(s) |
|---|---|
| A Requirements | docs/Requirements_Specification.pdf; requirements.md |
| B Analysis and design | docs/Analysis_and_Design_Models.pdf; models.md; diagrams/ (source + images) |
| C Tests | docs/Test_Plan_and_Report.pdf; test_cases.csv; defect_log.csv; evidence/; tests/ |
| D Traceability | docs/Traceability_Matrix.pdf; traceability.csv |
| E Implementation | src/ |
| F Engineering process | docs/Change_and_Process_Evidence.pdf; change_request.md; task_board.md; code_review.md; Git log |
| G Reflection | docs/Reflection.pdf; reflection.md |

The repository contains actual incremental commits and merged feature branches. Inspect with `git log --oneline --graph --all` and `git branch`. CR-01 was a simulated change request accepted and implemented in the rejection-reason branch.

## Submission
Extract the complete ZIP, including the hidden `.git` directory. Create an empty GitHub repository and push main plus feature branches using Git, not file upload, to preserve history. Verify the link and submit it to the assessment portal.

## Limitations and AI disclosure
This is an AI-assisted draft of an individual assessment, not a production service or evidence of independent student work. Code, tests and engineering history were actually generated and executed in the draft environment. Review and run it independently, verify instructor AI permissions, and be prepared to explain the design. See reflection.md. Stakeholder requirements are assumptions based on the brief and desk research; CR-01 is simulated.

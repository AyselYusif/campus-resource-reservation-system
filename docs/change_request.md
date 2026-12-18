# Change Request CR-01 - Require a recorded rejection reason
**Status:** implemented in feature/rejection-reason; verified after implementation.
**Origin:** simulated coordinator request (explicitly an engineering exercise, not a real stakeholder interview).
**Baseline:** FR-05 allowed rejection without explanation. Consequence: borrowers could see REJECTED but not understand why or revise their request.
**Request:** require a trimmed 1–200 character reason for rejection; store it, show it when listing reservations; approval must reject a supplied note.
**Decision:** accept as a Must (FR-08); improves clarity and accountability without widening the core workflow. Alternatives: optional note (incomplete feedback); separate messaging service (larger scope).
**Impact:** FR-05/07/08, NFR-04; UC-05 Review and UC-07 List; state transition PENDING → REJECTED guarded by valid reason; domain and ERD Reservation.decision_note, design service.review(...,reason), CLI --reason, transaction update, tests T13/T14/T18/T25/T26. Additive nullable column for legacy data (historical rejected rows may have no note), migration in Database.initialize; no change to existing reservation status or keys.
**Acceptance:** valid reasons at both length boundaries; reject empty or overlong reasons without state change, persisted and displayed reason; approval rejects supplied note; regression suite stays green.
**Delivery plan:** update requirement, schema migration, service and CLI; update models, trace matrix, tests and documentation; commit on branch and merge.

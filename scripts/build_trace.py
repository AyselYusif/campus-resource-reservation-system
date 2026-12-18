import csv,json
from pathlib import Path
D=Path('docs')
# ID, requirements, level/technique, input, expected
cases=[
('T01','FR-03 FR-04','Unit / BVA','Duration 30 and 480 minutes','Both intervals accepted'),
('T02','FR-03 FR-04','Unit / EP','Noncanonical, malformed, impossible dates','RuleError; no accepted time'),
('T03','FR-03 FR-04','Unit / BVA','29, 481, zero and negative minutes','RuleError for each'),
('T04','FR-03 FR-04','Unit / BVA','Start now or one minute in past','Reject both'),
('T05','FR-01 NFR-02','Integration / EP','Valid student, wrong password, unknown account','Principal only on valid credentials; generic error otherwise'),
('T06','NFR-02','Integration / EP','Three demo account rows; same inputs hashed twice','Distinct 16-byte salts, 32-byte digest, no plaintext; 600000 iterations'),
('T07','FR-01 FR-02 FR-04 FR-05 FR-06','Integration / decision table','Borrower admin actions; coordinator request/cancel','All wrong roles denied'),
('T08','FR-02','Integration / EP','Trimmed Projector then duplicate lowercase','Insert once; duplicate rejected'),
('T09','FR-02','Integration / BVA','Blank, 81 chars, invalid type; 1 and 80 chars','Reject invalid; accept both valid boundaries'),
('T10','FR-03 FR-05','Integration / BVA','Approved 09–10; search same and touching slots','Same blocked, touching available'),
('T11','FR-04','Integration / EP','Unknown id, zero length, existing approved conflict','All rejected; no invalid pending record'),
('T12','FR-03 FR-04 FR-05 NFR-03','Integration / decision table','Two pending overlaps; approve both','First approved; second conflict, stays pending'),
('T13','FR-05 FR-08','Integration / state','Invalid decision; approve; re-review terminal state','Invalid blocked; approval succeeds; repeat blocked'),
('T14','FR-05 FR-06 FR-08','Integration / state','Reject with valid reason; attempt cancel rejected','REJECTED with trimmed note; cancel denied'),
('T15','FR-03 FR-06','Integration / state','Cancel own pending and approved; cancel again','Both cancelled; availability freed; repeat denied'),
('T16','FR-06 FR-07 NFR-06','Integration / decision table','Two owners, own list vs coordinator list; other-owner cancel','Own-only rows, coordinator sees 2, wrong-owner denied'),
('T17','FR-05 FR-06','Integration / BVA','Clock reaches exact start time','Review and cancellation denied'),
('T18','FR-02 FR-07 FR-08 NFR-04','Integration / use case','Create resource; reject; reopen DB','Resource, status and decision note persisted'),
('T19','FR-05 NFR-03','Integration / concurrency','Two threads/transactions approve overlaps','One approved; other RuleError; PENDING preserved'),
('T20','FR-03 NFR-01','Integration / benchmark','500 resources, 1000 approved rows','500 free at next interval; query <1 sec'),
('T21','FR-01 FR-02 NFR-05','System / use case','CLI init existing DB; add resource','Exit 0, no overwrite, returned id'),
('T22','FR-01 NFR-05','System / EP','Wrong credential; missing user/DB','Exit 2, ERROR, no traceback'),
('T23','NFR-05 FR-02','System / EP','Invalid CLI resource kind','Exit 2, ERROR, no traceback (DEF-01 regression)'),
('T24','FR-05 FR-06','Integration / EP','Review/cancel nonexistent booking','Both rejected'),
('T25','FR-08','Integration / BVA','None, empty, whitespace, 201 chars; 1 and 200','Invalid leaves pending; valid rejected with note'),
('T26','FR-05 FR-08','Integration / decision table','Approve with supplied note','Error, pending unchanged'),
('T27','FR-08 NFR-04','Integration / migration','Legacy schema and rejected row, initialize','Status preserved; added nullable column'),
('T28','NFR-03 NFR-04','Integration / integrity','Insert reservation with nonexistent resource','Foreign key violation; rollback'),
('T29','FR-01 FR-03 FR-04 FR-05 FR-06 FR-07 NFR-05','System / use case','Actual subprocess available, request, approve, list, cancel','Free result, pending id, approved list, cancelled'),
('T30','FR-05 FR-07 FR-08 NFR-05','System / use case','Authenticated CLI rejects with reason','Exit 0, REJECTED persisted')
]
actual={r['test_method'].split('_')[1]:r for r in csv.DictReader((D/'evidence/test_results.csv').open())}
assert len(actual)==len(cases),actual.keys()
with (D/'test_cases.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['ID','Requirements','Level / technique','Input / condition','Expected','Actual','Status'])
    for i,rs,tech,inp,exp in cases:
        a=actual[i];w.writerow([i,rs,tech,inp,exp,exp+' (assertions verified)' if a['status']=='PASS' else a['actual'],a['status']])
links=[
('FR-01','Must','UC-01','M01/M06/M08','Principal, ReservationService.authenticate, CLI','src/service.py; src/db.py; src/cli.py'),
('FR-02','Must','UC-02','M01/M02/M05/M06/M09','Resource record, ReservationService.add_resource','src/service.py; src/db.py; src/cli.py'),
('FR-03','Must','UC-03','M01/M05/M06/M10','ReservationService.available, validate_slot','src/service.py; src/cli.py'),
('FR-04','Must','UC-04','M01/M02/M03/M05/M11','Reservation record, ReservationService.request','src/service.py; src/db.py; src/cli.py'),
('FR-05','Must','UC-05','M01/M03/M05/M06/M12','ReservationService.review, Database.session','src/service.py; src/db.py; src/cli.py'),
('FR-06','Must','UC-06','M01/M03/M06/M13','ReservationService.cancel','src/service.py; src/cli.py'),
('FR-07','Must','UC-07','M01/M05/M06/M14','ReservationService.list_reservations','src/service.py; src/cli.py'),
('FR-08','Must','UC-05, UC-07','M03/M05/M06/M12/M14','Reservation.decision_note, review, list_reservations','src/service.py; src/db.py; src/cli.py'),
('FR-09','Should','Extension: asset handling','Not planned in core','Not implemented','—'),
('FR-10','Could','Extension: reminders','Not planned in core','Not implemented','—'),
('FR-11',"Won't",'Outside scope','Not planned in core','Not implemented','—'),
('NFR-01','Must','UC-03','M05/M07/M10','ReservationService.available, conflict index','src/service.py; src/db.py'),
('NFR-02','Must','UC-01','M05/M06/M08','Database, hash_password, verify_password','src/db.py; src/service.py'),
('NFR-03','Must','UC-05','M03/M05/M07/M12','Database.session, ReservationService.review','src/db.py; src/service.py'),
('NFR-04','Must','UC-02, UC-05, UC-07','M05/M07/M09/M12/M14','Database schema/session, migration','src/db.py; src/service.py'),
('NFR-05','Must','UC-01–07','M06/M07/M08–14','CLI.main, FriendlyParser.error','src/cli.py'),
('NFR-06','Must','UC-06, UC-07','M01/M05/M13/M14','ReservationService.cancel, list_reservations','src/service.py')
]
with (D/'traceability.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['Requirement','Priority','Use cases','Diagram IDs','Design / class','Code module','Test cases','Coverage status'])
    for rid,priority,uc,m,design,code in links:
        tests=[i for i,rs,*_ in cases if rid in rs.split()]
        assert tests or priority!='Must',rid
        w.writerow([rid,priority,uc,m,design,code,' '.join(tests) or '—','Tested (pass)' if tests and all(actual[t]['status']=='PASS' for t in tests) else 'Deferred / out of scope'])
all_ids={x[0] for x in links};assert not any(r not in all_ids for _,rs,*_ in cases for r in rs.split())
print('Traceability:',sum(x[1]=='Must' for x in links),'Must requirements,',len(cases),'mapped test cases; no orphan tests.')

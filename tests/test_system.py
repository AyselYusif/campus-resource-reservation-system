import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch
from src.db import Database, hash_password, ITERATIONS, SCHEMA
from src.service import ReservationService, RuleError, parse_time, validate_slot
from src.cli import main

NOW=datetime(2030,1,1,8,0,tzinfo=timezone.utc)
A='2030-01-01T09:00Z'; B='2030-01-01T10:00Z'; C='2030-01-01T11:00Z'
class ReservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_dir=tempfile.TemporaryDirectory()
        cls.base=Path(cls.base_dir.name)/'base.db'
        db=Database(cls.base);db.init_demo()
        svc=ReservationService(db,lambda:NOW)
        cls.student=svc.authenticate('student','demo-student')
        cls.staff=svc.authenticate('staff','demo-staff')
        cls.coordinator=svc.authenticate('coordinator','demo-coordinator')
    @classmethod
    def tearDownClass(cls):cls.base_dir.cleanup()
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'test.db'
        shutil.copyfile(self.base,self.path)
        self.db=Database(self.path);self.s=ReservationService(self.db,lambda:NOW)
    def state(self,bid):
        return next(x['status'] for x in self.s.list_reservations(self.coordinator) if x['id']==bid)
    def new(self,actor=None,start=A,end=B,rid=1):
        return self.s.request(actor or self.student,rid,start,end)
    def test_T01_duration_boundaries(self):
        for end in ['2030-01-01T09:30Z','2030-01-01T17:00Z']:
            with self.subTest(end=end):self.assertIsNotNone(validate_slot(A,end,NOW))
    def test_T02_invalid_time_formats(self):
        for t in ['2030-1-01T09:00Z','2030-02-30T09:00Z','2030-01-01 09:00','2030-01-01T09:00+04:00',None]:
            with self.subTest(t=t),self.assertRaisesRegex(RuleError,'UTC timestamps'):parse_time(t)
    def test_T03_duration_invalid_partitions(self):
        for end in ['2030-01-01T09:29Z','2030-01-01T17:01Z','2030-01-01T09:00Z','2030-01-01T08:59Z']:
            with self.subTest(end=end),self.assertRaisesRegex(RuleError,'Duration'):validate_slot(A,end,NOW)
    def test_T04_start_not_future(self):
        for start in ['2030-01-01T08:00Z','2030-01-01T07:59Z']:
            with self.subTest(start=start),self.assertRaisesRegex(RuleError,'future'):validate_slot(start,B,NOW)
    def test_T05_authentication(self):
        self.assertEqual(self.s.authenticate('student','demo-student'),self.student)
        for u,p in [('student','wrong'),('missing','demo-student')]:
            with self.assertRaisesRegex(RuleError,'Invalid credentials'):self.s.authenticate(u,p)
    def test_T06_password_storage(self):
        with self.db.session() as c:rows=c.execute('SELECT salt,digest FROM users').fetchall()
        self.assertEqual(ITERATIONS,600000)
        self.assertEqual(len({r['salt'] for r in rows}),3)
        self.assertTrue(all(len(r['salt'])==16 and len(r['digest'])==32 for r in rows))
        self.assertNotIn(b'demo-student',self.path.read_bytes())
        self.assertNotEqual(hash_password('same')[0],hash_password('same')[0])
    def test_T07_role_permissions(self):
        bid=self.new()
        for fn,args in [(self.s.add_resource,(self.student,'Z','ROOM')),
                        (self.s.review,(self.student,bid,'approve')),
                        (self.s.request,(self.coordinator,1,A,B)),
                        (self.s.cancel,(self.coordinator,bid))]:
            with self.assertRaisesRegex(RuleError,'Permission denied'):fn(*args)
    def test_T08_resource_creation_uniqueness(self):
        rid=self.s.add_resource(self.coordinator,' Projector ','EQUIPMENT')
        self.assertTrue(any(r['id']==rid and r['name']=='Projector' for r in self.s.available(self.student,A,B)))
        with self.assertRaisesRegex(RuleError,'already exists'):self.s.add_resource(self.coordinator,'projector','ROOM')
    def test_T09_invalid_resource_fields(self):
        for name,kind in [('','ROOM'),('x'*81,'ROOM'),('Lab','INVALID')]:
            with self.assertRaisesRegex(RuleError,'Name must'):self.s.add_resource(self.coordinator,name,kind)
        for name in ['x','y'*80]:self.assertIsInstance(self.s.add_resource(self.coordinator,name,'ROOM'),int)
    def test_T10_available_approved_and_touching(self):
        bid=self.new();self.s.review(self.coordinator,bid,'approve')
        self.assertNotIn(1,[x['id'] for x in self.s.available(self.student,A,B)])
        self.assertIn(1,[x['id'] for x in self.s.available(self.student,B,C)])
        self.assertIn(1,[x['id'] for x in self.s.available(self.student,'2030-01-01T08:01Z',A)])
    def test_T11_request_invalid_or_conflicting(self):
        with self.assertRaisesRegex(RuleError,'Resource not found'):self.new(rid=999)
        with self.assertRaisesRegex(RuleError,'Duration'):self.new(end=A)
        bid=self.new();self.s.review(self.coordinator,bid,'approve')
        with self.assertRaisesRegex(RuleError,'already booked'):self.new(self.staff)
    def test_T12_pending_conflict_approval(self):
        b1=self.new();b2=self.new(self.staff)
        self.assertEqual(self.state(b1),'PENDING')
        self.assertIn(1,[x['id'] for x in self.s.available(self.student,A,B)])
        self.assertEqual(self.s.review(self.coordinator,b1,'approve'),'APPROVED')
        with self.assertRaisesRegex(RuleError,'Approval conflict'):self.s.review(self.coordinator,b2,'approve')
        self.assertEqual(self.state(b2),'PENDING')
    def test_T13_review_terminal_and_invalid_decision(self):
        bid=self.new()
        with self.assertRaisesRegex(RuleError,'Decision'):self.s.review(self.coordinator,bid,'wrong')
        self.assertEqual(self.s.review(self.coordinator,bid,'approve'),'APPROVED')
        with self.assertRaisesRegex(RuleError,'future pending'):self.s.review(self.coordinator,bid,'reject','reason')
    def test_T14_rejection_state(self):
        bid=self.new()
        self.assertEqual(self.s.review(self.coordinator,bid,'reject',' unavailable '),'REJECTED')
        self.assertEqual(self.s.list_reservations(self.student)[0]['decision_note'],'unavailable')
        with self.assertRaises(RuleError):self.s.cancel(self.student,bid)
    def test_T15_cancel_and_release(self):
        b1=self.new();self.assertEqual(self.s.cancel(self.student,b1),'CANCELLED')
        b2=self.new();self.s.review(self.coordinator,b2,'approve')
        self.assertEqual(self.s.cancel(self.student,b2),'CANCELLED')
        self.assertIn(1,[x['id'] for x in self.s.available(self.student,A,B)])
        with self.assertRaises(RuleError):self.s.cancel(self.student,b2)
    def test_T16_owner_privacy(self):
        b1=self.new();b2=self.new(self.staff)
        self.assertEqual([x['id'] for x in self.s.list_reservations(self.student)],[b1])
        self.assertEqual(len(self.s.list_reservations(self.coordinator)),2)
        with self.assertRaisesRegex(RuleError,'Permission denied'):self.s.cancel(self.staff,b1)
        self.assertEqual(self.state(b1),'PENDING')
    def test_T17_started_reservation(self):
        bid=self.new()
        self.s.clock=lambda:datetime(2030,1,1,9,0,tzinfo=timezone.utc)
        with self.assertRaisesRegex(RuleError,'future pending'):self.s.review(self.coordinator,bid,'approve')
        with self.assertRaisesRegex(RuleError,'future'):self.s.cancel(self.student,bid)
    def test_T18_persistence(self):
        rid=self.s.add_resource(self.coordinator,'New Room','ROOM')
        bid=self.new(rid=rid);self.s.review(self.coordinator,bid,'reject','maintenance')
        reopened=ReservationService(Database(self.path),lambda:NOW)
        self.assertEqual(reopened.list_reservations(self.student)[0]['decision_note'],'maintenance')
        self.assertEqual(reopened.list_reservations(self.student)[0]['status'],'REJECTED')
        self.assertIn(rid,[r['id'] for r in reopened.available(self.student,A,B)])
    def test_T19_concurrent_approval(self):
        b1=self.new();b2=self.new(self.staff);barrier=threading.Barrier(2)
        outcomes=[];lock=threading.Lock()
        def do(bid):
            barrier.wait(timeout=4)
            try:result=ReservationService(Database(self.path),lambda:NOW).review(self.coordinator,bid,'approve')
            except RuleError as e:result=str(e)
            with lock:outcomes.append(result)
        t1=threading.Thread(target=do,args=(b1,));t2=threading.Thread(target=do,args=(b2,))
        t1.start();t2.start();t1.join(8);t2.join(8)
        self.assertEqual(outcomes.count('APPROVED'),1)
        self.assertTrue(any('Approval conflict' in x for x in outcomes))
        self.assertEqual(sorted([self.state(b1),self.state(b2)]),['APPROVED','PENDING'])
    def test_T20_availability_performance(self):
        with self.db.session(write=True) as c:
            c.executemany('INSERT INTO resources(name,kind) VALUES (?,?)',[(f'R {i}','ROOM') for i in range(3,501)])
            rows=[(i,self.student.id,start,end,'APPROVED') for i in range(1,501) for start,end in [(A,B),(B,C)]]
            c.executemany('INSERT INTO reservations(resource_id,borrower_id,start_utc,end_utc,status) VALUES (?,?,?,?,?)',rows)
        before=time.perf_counter()
        available=self.s.available(self.student,C,'2030-01-01T12:00Z')
        elapsed=time.perf_counter()-before
        Path('docs/evidence').mkdir(parents=True,exist_ok=True)
        Path('docs/evidence/performance.json').write_text(json.dumps({'resources':500,'approved_reservations':1000,'available':len(available),'elapsed_seconds':elapsed,'threshold_seconds':1.0},indent=2))
        self.assertEqual(len(available),500);self.assertLess(elapsed,1.0)
    def test_T21_cli_success_and_idempotent_demo(self):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(['--db',str(self.path),'init-demo']),0)
            with patch.dict(os.environ,{'CRRS_PASSWORD':'demo-coordinator'}):
                self.assertEqual(main(['--db',str(self.path),'--user','coordinator','add-resource','New Device','EQUIPMENT']),0)
        self.assertIn('existing data preserved',out.getvalue())
        self.assertIn('resource_id',out.getvalue())
    def test_T22_cli_expected_errors(self):
        for args,passwd in [(['--db',str(self.path),'--user','student','list'],'wrong'),
                            (['--db',str(self.path),'list'],''),
                            (['--db',str(self.path)+'none','--user','student','list'],'demo-student')]:
            err=io.StringIO()
            with patch.dict(os.environ,{'CRRS_PASSWORD':passwd}), contextlib.redirect_stderr(err):
                self.assertEqual(main(args),2)
            self.assertIn('ERROR:',err.getvalue());self.assertNotIn('Traceback',err.getvalue())
    def test_T23_parser_error_format(self):
        err=io.StringIO()
        with contextlib.redirect_stderr(err),self.assertRaises(SystemExit) as e:
            main(['add-resource','x','INVALID'])
        self.assertEqual(e.exception.code,2);self.assertIn('ERROR:',err.getvalue());self.assertNotIn('Traceback',err.getvalue())
    def test_T24_missing_reservation(self):
        for fn,args in [(self.s.review,(self.coordinator,999,'approve')),(self.s.cancel,(self.student,999))]:
            with self.assertRaisesRegex(RuleError,'Reservation not found'):fn(*args)
    def test_T25_rejection_reason_boundaries(self):
        bid=self.new()
        for reason in [None,'','   ','x'*201]:
            with self.subTest(reason=str(reason)[:10]),self.assertRaisesRegex(RuleError,'Rejection reason'):self.s.review(self.coordinator,bid,'reject',reason)
            self.assertEqual(self.state(bid),'PENDING')
        for reason in ['x','z'*200]:
            b=self.new();self.assertEqual(self.s.review(self.coordinator,b,'reject',reason),'REJECTED')
            self.assertEqual(next(x['decision_note'] for x in self.s.list_reservations(self.student) if x['id']==b),reason)
    def test_T26_approve_rejects_note(self):
        bid=self.new()
        with self.assertRaisesRegex(RuleError,'does not accept'):self.s.review(self.coordinator,bid,'approve','note')
        self.assertEqual(self.state(bid),'PENDING')
    def test_T27_legacy_schema_migration(self):
        legacy=Path(self.tmp.name)/'legacy.db'
        with sqlite3.connect(legacy) as c:
            c.executescript(SCHEMA.replace('  decision_note TEXT CHECK(decision_note IS NULL OR length(decision_note) BETWEEN 1 AND 200),\n',''))
            c.execute("INSERT INTO users(id,username,role,salt,digest) VALUES(1,'legacy','BORROWER',?,?)",(b'x'*16,b'y'*32))
            c.execute("INSERT INTO resources(id,name,kind) VALUES(1,'Old','ROOM')")
            c.execute("INSERT INTO reservations(id,resource_id,borrower_id,start_utc,end_utc,status) VALUES(1,1,1,?,?,'REJECTED')",(A,B))
        db=Database(legacy);db.initialize()
        with db.session() as c:
            row=c.execute('SELECT status,decision_note FROM reservations').fetchone()
            self.assertEqual(tuple(row),('REJECTED',None))
    def test_T28_foreign_key_integrity(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.db.session(write=True) as c:
                c.execute("INSERT INTO reservations(resource_id,borrower_id,start_utc,end_utc,status) VALUES(999,?,?,?,'PENDING')",(self.student.id,A,B))
    def test_T29_cli_end_to_end(self):
        # Use actual future dates so the real clock in the CLI is respected.
        future=datetime.now(timezone.utc).replace(second=0,microsecond=0)+timedelta(days=2)
        st=future.strftime('%Y-%m-%dT%H:%MZ');en=(future+timedelta(hours=1)).strftime('%Y-%m-%dT%H:%MZ')
        def call(user,password,action):
            env=dict(os.environ,CRRS_PASSWORD=password)
            result=subprocess.run([sys.executable,'-m','src.cli','--db',str(self.path),'--user',user,*action],
                                  env=env,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            return json.loads(result.stdout)
        self.assertIn(1,[r['id'] for r in call('student','demo-student',['available',st,en])])
        req=call('student','demo-student',['request','1',st,en]);bid=str(req['reservation_id'])
        self.assertEqual(call('coordinator','demo-coordinator',['review',bid,'approve'])['status'],'APPROVED')
        rows=call('student','demo-student',['list']);self.assertEqual(rows[0]['status'],'APPROVED')
        self.assertEqual(call('student','demo-student',['cancel',bid])['status'],'CANCELLED')
    def test_T30_cli_review_rejection(self):
        # In-process CLI integration with clock patched to test fixed dates.
        bid=self.new();out=io.StringIO()
        with patch.dict(os.environ,{'CRRS_PASSWORD':'demo-coordinator'}),contextlib.redirect_stdout(out),patch('src.cli.ReservationService',return_value=self.s):
            self.assertEqual(main(['--db',str(self.path),'--user','coordinator','review',str(bid),'reject','--reason','not available']),0)
        self.assertIn('REJECTED',out.getvalue())

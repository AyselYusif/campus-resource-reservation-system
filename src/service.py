"""Application service: permission checks, validation and atomic booking decisions."""
from dataclasses import dataclass
from datetime import datetime, timezone
import sqlite3
from .db import Database, verify_password

class RuleError(ValueError):
    """Expected business or validation failure."""

@dataclass(frozen=True)
class Principal:
    id: int
    username: str
    role: str

FORMAT='%Y-%m-%dT%H:%MZ'
def parse_time(value):
    try:
        dt=datetime.strptime(value,FORMAT).replace(tzinfo=timezone.utc)
        if dt.strftime(FORMAT)!=value:
            raise ValueError()
        return dt
    except (ValueError,TypeError):
        raise RuleError('Use UTC timestamps YYYY-MM-DDTHH:MMZ') from None

def validate_slot(start,end,now):
    a,b=parse_time(start),parse_time(end)
    if a<=now:
        raise RuleError('Start must be in the future')
    minutes=(b-a).total_seconds()/60
    if not 30<=minutes<=480:
        raise RuleError('Duration must be 30 to 480 minutes')
    return a,b

def require_role(actor,role):
    if actor.role!=role:
        raise RuleError('Permission denied')

class ReservationService:
    def __init__(self, db: Database, clock=lambda:datetime.now(timezone.utc)):
        self.db=db
        self.clock=clock
    def authenticate(self,username,password):
        with self.db.session() as c:
            row=c.execute('SELECT * FROM users WHERE username=?',(username,)).fetchone()
        if row is None or not verify_password(password,row['salt'],row['digest']):
            raise RuleError('Invalid credentials')
        return Principal(row['id'],row['username'],row['role'])
    def add_resource(self, actor, name, kind):
        require_role(actor,'COORDINATOR')
        name=name.strip()
        if not 1<=len(name)<=80 or kind not in ('ROOM','EQUIPMENT'):
            raise RuleError('Name must have 1-80 characters; kind must be ROOM or EQUIPMENT')
        try:
            with self.db.session(write=True) as c:
                return c.execute('INSERT INTO resources(name,kind) VALUES (?,?)',(name,kind)).lastrowid
        except sqlite3.IntegrityError:
            raise RuleError('Resource name already exists') from None
    def available(self,actor,start,end):
        validate_slot(start,end,self.clock())
        with self.db.session() as c:
            rows=c.execute("""SELECT r.id,r.name,r.kind FROM resources r
                WHERE NOT EXISTS (SELECT 1 FROM reservations b
                  WHERE b.resource_id=r.id AND b.status='APPROVED'
                    AND b.start_utc < ? AND b.end_utc > ?) ORDER BY r.id""",(end,start))
            return [dict(r) for r in rows]
    @staticmethod
    def _conflict(c,rid,start,end):
        return c.execute("""SELECT 1 FROM reservations WHERE resource_id=? AND status='APPROVED'
                            AND start_utc < ? AND end_utc > ? LIMIT 1""",(rid,end,start)).fetchone() is not None
    @staticmethod
    def _booking(c,bid):
        row=c.execute('SELECT * FROM reservations WHERE id=?',(bid,)).fetchone()
        if row is None:
            raise RuleError('Reservation not found')
        return row
    def request(self,actor,rid,start,end):
        require_role(actor,'BORROWER')
        validate_slot(start,end,self.clock())
        with self.db.session(write=True) as c:
            if c.execute('SELECT 1 FROM resources WHERE id=?',(rid,)).fetchone() is None:
                raise RuleError('Resource not found')
            if self._conflict(c,rid,start,end):
                raise RuleError('Resource already booked for this interval')
            return c.execute("""INSERT INTO reservations(resource_id,borrower_id,start_utc,end_utc,status)
                                VALUES (?,?,?,?,'PENDING')""",(rid,actor.id,start,end)).lastrowid
    def review(self,actor,bid,decision,reason=None):
        require_role(actor,'COORDINATOR')
        if decision not in ('approve','reject'):
            raise RuleError('Decision must be approve or reject')
        note=reason.strip() if reason is not None else None
        if decision=='reject' and (not note or len(note)>200):
            raise RuleError('Rejection reason must have 1-200 characters')
        if decision=='approve' and reason is not None:
            raise RuleError('Approval does not accept a reason')
        with self.db.session(write=True) as c:
            b=self._booking(c,bid)
            if b['status']!='PENDING' or parse_time(b['start_utc'])<=self.clock():
                raise RuleError('Only a future pending reservation can be reviewed')
            status='APPROVED' if decision=='approve' else 'REJECTED'
            if status=='APPROVED' and self._conflict(c,b['resource_id'],b['start_utc'],b['end_utc']):
                raise RuleError('Approval conflict: resource already booked')
            c.execute('UPDATE reservations SET status=?,decision_note=? WHERE id=?',(status,note,bid))
            return status
    def cancel(self,actor,bid):
        require_role(actor,'BORROWER')
        with self.db.session(write=True) as c:
            b=self._booking(c,bid)
            if b['borrower_id']!=actor.id:
                raise RuleError('Permission denied')
            if b['status'] not in ('PENDING','APPROVED') or parse_time(b['start_utc'])<=self.clock():
                raise RuleError('Only your future pending or approved reservation can be cancelled')
            c.execute("UPDATE reservations SET status='CANCELLED' WHERE id=?",(bid,))
            return 'CANCELLED'
    def list_reservations(self,actor):
        sql="""SELECT b.id,r.name AS resource,u.username AS borrower,b.start_utc,b.end_utc,b.status,b.decision_note
               FROM reservations b JOIN resources r ON r.id=b.resource_id JOIN users u ON u.id=b.borrower_id"""
        params=()
        if actor.role=='BORROWER':
            sql+=' WHERE b.borrower_id=?'
            params=(actor.id,)
        with self.db.session() as c:
            return [dict(r) for r in c.execute(sql+' ORDER BY b.id',params)]

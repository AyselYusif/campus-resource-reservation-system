"""Command-line interface. Normal actions authenticate before application service calls."""
import argparse
import getpass
import json
import os
import sqlite3
import sys
from .db import Database
from .service import ReservationService, RuleError

class FriendlyParser(argparse.ArgumentParser):
    def error(self,message):
        self.exit(2, f'ERROR: {message}\n')

def parser():
    p=FriendlyParser(description='Campus Resource Reservation System')
    p.add_argument('--db',default='campus.db',help='SQLite database path')
    p.add_argument('--user',help='Demo username; prompted password or CRRS_PASSWORD environment variable')
    sub=p.add_subparsers(dest='action',required=True)
    sub.add_parser('init-demo',help='Initialize synthetic demo accounts and catalog')
    q=sub.add_parser('add-resource');q.add_argument('name');q.add_argument('kind',choices=['ROOM','EQUIPMENT'])
    for action in ('available','request'):
        q=sub.add_parser(action)
        if action=='request':q.add_argument('resource_id',type=int)
        q.add_argument('start');q.add_argument('end')
    q=sub.add_parser('review');q.add_argument('reservation_id',type=int);q.add_argument('decision',choices=['approve','reject']);q.add_argument('--reason')
    q=sub.add_parser('cancel');q.add_argument('reservation_id',type=int)
    sub.add_parser('list')
    return p
def main(argv=None):
    args=parser().parse_args(argv)
    db=Database(args.db)
    try:
        if args.action=='init-demo':
            if not db.init_demo():
                print('Demo already initialized; existing data preserved.')
            else:
                print('Demo initialized (coordinator, student, staff); see README for demonstration passwords.')
            return 0
        if not db.path.is_file():raise RuleError('Initialize a local database with init-demo first')
        if not args.user:raise RuleError('Provide --user before the command')
        password=os.environ.get('CRRS_PASSWORD')
        if password is None:password=getpass.getpass('Password: ')
        db.initialize() # Applies additive CR-01 migration to older demo DBs.
        service=ReservationService(db)
        actor=service.authenticate(args.user,password)
        if args.action=='add-resource': result={'resource_id':service.add_resource(actor,args.name,args.kind)}
        elif args.action=='available': result=service.available(actor,args.start,args.end)
        elif args.action=='request':result={'reservation_id':service.request(actor,args.resource_id,args.start,args.end),'status':'PENDING'}
        elif args.action=='review':result={'status':service.review(actor,args.reservation_id,args.decision,args.reason)}
        elif args.action=='cancel':result={'status':service.cancel(actor,args.reservation_id)}
        else:result=service.list_reservations(actor)
        print(json.dumps(result,indent=2))
        return 0
    except (RuleError,sqlite3.Error,OSError,EOFError) as exc:
        print(f'ERROR: {exc}',file=sys.stderr)
        return 2

if __name__=='__main__':
    sys.exit(main())

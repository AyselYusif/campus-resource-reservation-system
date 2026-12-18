"""Run all tests and write actual result status per test case."""
import csv
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
class Results(unittest.TextTestResult):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);self.records=[]
    def addSuccess(self,test):
        super().addSuccess(test);self.records.append([test._testMethodName,'PASS','All assertions satisfied'])
    def addFailure(self,test,err):
        super().addFailure(test,err);self.records.append([test._testMethodName,'FAIL',str(err[1])])
    def addError(self,test,err):
        super().addError(test,err);self.records.append([test._testMethodName,'ERROR',str(err[1])])
    def addSubTest(self,test,subtest,err):
        super().addSubTest(test,subtest,err)
        if err:self.records.append([test._testMethodName,'FAIL',str(err[1])])
suite=unittest.defaultTestLoader.discover('tests')
r=unittest.TextTestRunner(verbosity=2,resultclass=Results).run(suite)
p=Path('docs/evidence/test_results.csv');p.parent.mkdir(parents=True,exist_ok=True)
with p.open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['test_method','status','actual']);w.writerows(r.records)
sys.exit(0 if r.wasSuccessful() else 1)

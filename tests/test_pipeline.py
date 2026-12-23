import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import json
import sqlite3

from pipeline import aggregate, index, simulate
from investigate import Evidence


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.path=Path(cls.temp.name)/'test.sqlite'
        cls.report=index(simulate(), cls.path, True)
        cls.agent=Evidence(cls.path)

    def test_metrics(self):
        expected=json.loads(Path('web/metrics.json').read_text())
        self.assertEqual(self.report,expected)

    def test_bounded_inputs(self):
        for bad in [(-1,'a','b',1,0),(0,'a','b',float('nan'),0),(0,'x','y',1,4)]:
            with self.assertRaises(ValueError):
                list(aggregate([bad]))
        for value in [0,51,'1',True]:
            with self.assertRaises(ValueError):
                self.agent.alerts(value)

    def test_safe_failure(self):
        with self.assertRaises(FileExistsError):
            index([],self.path)
        invalid=Path(self.temp.name)/'bad.sqlite'
        with self.assertRaises(ValueError):
            index([(3,'x','y',1,0),(1,'x','y',2,1)],invalid)
        self.assertFalse(invalid.exists())

    def test_agent(self):
        cases=json.loads(Path('web/cases.json').read_text())
        for row, expected in zip(self.agent.alerts(50),cases,strict=True):
            actual=self.agent.investigate(row['service'],row['region'],row['minute'])
            self.assertEqual(actual,expected)
            self.assertEqual(len(actual['history']),16)
            self.assertEqual(bool(actual['signals']), 'check_peer_regions' in actual['steps'])
        self.assertTrue(any(c['state']=='inconclusive' for c in cases))

    def test_read_only(self):
        with self.assertRaises(sqlite3.OperationalError):
            self.agent.query('DELETE FROM windows')
        with self.assertRaises(ValueError):
            self.agent.window('../logs','east',540)

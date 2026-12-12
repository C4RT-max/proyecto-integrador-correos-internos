#!/usr/bin/env python3
"""Datos sintéticos exclusivos de prueba; nunca se incorporan a resultados reales."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).parent/'evaluation'))
from model import Study,TASKS,ERROR_TYPES,summary
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.now=100.;self.s=Study(self.tmp.name,True,lambda:self.now)
    def begin(self,p='P1',task='login',rnd=1):self.s.begin(dict(participant=p,task=task,round=rnd,consent=True,external=True,thresholds=True))
    def data(self):return dict(rating=4,success=True,help=False,observer_validated=True,errors=dict.fromkeys(ERROR_TYPES,0),comment='')
    def finish(self):self.now+=7.5;self.s.stop();self.s.save(self.data())
    def test_timer_excludes_rating(self):
        self.begin();self.now+=12.5;self.s.stop();self.now+=30;self.s.save(self.data());self.assertEqual(self.s.rows[0]['seconds'],12.5)
    def test_abandon_and_help(self):
        self.begin();self.s.stop(True);self.s.save(self.data());self.assertFalse(self.s.rows[0]['success']);self.begin(task='enviar');self.s.stop();d=self.data();d['help']=True;self.s.save(d);self.assertEqual(summary(self.s.rows)['completadas_sin_ayuda'],0)
    def test_consent_sequence_duplicate(self):
        with self.assertRaises(ValueError):self.s.begin(dict(participant='P1',task='login'))
        with self.assertRaises(ValueError):self.begin(task='leer')
        self.begin();self.finish()
        with self.assertRaises(ValueError):self.begin()
        self.begin(rnd=2);self.finish();self.assertEqual(summary(self.s.rows)['observaciones'],1)
    def test_invalid_rating_and_observer(self):
        self.begin();self.s.stop();d=self.data();d['rating']=0
        with self.assertRaises(ValueError):self.s.save(d)
        d=self.data();d['observer_validated']=False
        with self.assertRaises(ValueError):self.s.save(d)
        self.assertEqual(len(self.s.rows),0)
    def test_csv_formula_and_private_fields(self):
        self.begin();self.s.stop();d=self.data();d['comment']='=1+1';self.s.save(d);self.assertIn("'=1+1",self.s.csv());self.assertNotIn('password',self.s.path.read_text());self.assertIn('SIMULACIÓN',self.s.path.read_text())
    def test_21_and_retest_separate(self):
        for p in ('P1','P2','P3'):
            for t,_ in TASKS:self.begin(p,t);self.finish()
        result=summary(self.s.rows);self.assertTrue(result['cumple_propuesta']);self.assertEqual(result['mediana_segundos'],7.5)
        self.begin(rnd=2);self.finish();self.assertEqual(summary(self.s.rows)['observaciones'],21)
        out=Path(os.environ.get('EVALUATION_EVIDENCE_DIR',str(Path(__file__).resolve().parents[1]/'docs/evidencias/revision-interfaz-2026-12-11/simulacion')))
        out.mkdir(parents=True,exist_ok=True);(out/'SIMULACION_NO_EVIDENCIA.json').write_text(json.dumps(self.s.export(),ensure_ascii=False,indent=2));(out/'SIMULACION_NO_EVIDENCIA.csv').write_text(self.s.csv())
if __name__=='__main__':unittest.main(verbosity=2)

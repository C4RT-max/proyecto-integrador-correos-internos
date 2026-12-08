#!/usr/bin/env python3
"""CP-13/20/23: production demo functions, controlled monotonic clock, no real waiting."""
import importlib.util, os, pathlib, unittest
from unittest.mock import patch
for user in ('martin','kevin','felipe','admin'):
 os.environ['DEMO_PASSWORD_'+user.upper()]='Demo-'+user+'-2026!'
spec=importlib.util.spec_from_file_location('auth_demo',pathlib.Path(__file__).resolve().parents[1]/'auth-demo/main.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
class ClockTests(unittest.TestCase):
 def setUp(self):
  a.sessions.clear();a.blocked.clear();a.fails.clear();self.now=1000.0
  self.clock=patch.object(a.time,'monotonic',lambda:self.now);self.clock.start()
 def tearDown(self):self.clock.stop()
 def login(self,u='martin',pw=None):return a.login(a.Login(user_id=u+'@interna',password=pw or 'Demo-'+u+'-2026!'))['token']
 def denied(self,code,fn):
  with self.assertRaises(a.HTTPException) as ex:fn()
  self.assertEqual(ex.exception.status_code,code)
 def test_CP13_block_900_seconds_and_isolation(self):
  for _ in range(5):self.denied(401,lambda:self.login(pw='wrong'))
  self.denied(429,self.login);self.assertTrue(self.login('kevin'))
  self.now+=899.999;self.denied(429,self.login)
  self.now+=.001;self.assertTrue(self.login())
 def test_CP20_idle_boundary_1800(self):
  token=self.login();self.now+=1799.999
  self.assertEqual(a.validate('Bearer '+token)['user_id'],'martin@interna')
  self.now+=1800;self.denied(401,lambda:a.validate('Bearer '+token))
  self.assertNotIn(token,a.sessions)
 def test_CP20_absolute_28800_despite_activity(self):
  token=self.login();start=self.now
  for seconds in range(1000,28001,1000):
   self.now=start+seconds;self.assertTrue(a.validate('Bearer '+token))
  self.now=start+28799.999;self.assertTrue(a.validate('Bearer '+token))
  self.now=start+28800;self.denied(401,lambda:a.validate('Bearer '+token))
 def test_CP23_failure_window_expires_and_success_resets(self):
  for _ in range(4):self.denied(401,lambda:self.login(pw='wrong'))
  self.now+=900;self.denied(401,lambda:self.login(pw='wrong'))
  self.assertEqual(len(a.fails['martin@interna']),1)
  self.assertTrue(self.login());self.assertNotIn('martin@interna',a.fails)
if __name__=='__main__':unittest.main(verbosity=2)

import json,os,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
import recovery
from backup_manager import Scheduler
class RecoveryTests(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.d=Path(self.t.name)
  for name,data in [('auth.json',{'a':{'password_hash':'$argon2id$test'}}),('mail.json',{'messages':{},'hidden':{},'read_by_user':{}})]:
   p=self.d/name;p.write_text(json.dumps(data));p.chmod(0o600)
  self.key=self.d/'custody/key';recovery.create_key(self.key);self.copy=self.d/'backups/copy.g9'
  with patch.object(recovery.time,'time',lambda:100000):recovery.backup(self.d/'auth.json',self.d/'mail.json',self.copy,self.key,True)
 def tearDown(self):self.t.cleanup()
 def test_accept_exactly_24_hours(self):
  with patch.object(recovery.time,'time',lambda:186400):self.assertEqual(recovery.restore(self.copy,self.d/'restore',self.key)['age_seconds'],86400)
 def test_reject_older_than_24_hours_before_writing(self):
  with patch.object(recovery.time,'time',lambda:186401):
   with self.assertRaises(ValueError):recovery.restore(self.copy,self.d/'restore',self.key)
  self.assertFalse((self.d/'restore').exists())
 def test_refuse_existing_destination(self):
  dest=self.d/'restore';dest.mkdir();(dest/'sentinel').write_text('conservar')
  with patch.object(recovery.time,'time',lambda:100001):
   with self.assertRaises(ValueError):recovery.restore(self.copy,dest,self.key)
  self.assertEqual((dest/'sentinel').read_text(),'conservar')
 def test_key_custody_not_inside_backups(self):
  s=Scheduler(self.d/'auth.json',self.d/'mail.json',self.key.parent,self.key,self.d/'state',lambda:None,lambda:None)
  self.assertFalse(s.tick());self.assertEqual(s.alerts[-1]['code'],'KEY_INSIDE_BACKUP_DESTINATION')
if __name__=='__main__':unittest.main(verbosity=2)

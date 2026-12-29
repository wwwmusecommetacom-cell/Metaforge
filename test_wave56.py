import unittest
from wave56_focus_garden import *
class T(unittest.TestCase):
 def test_grades(self):
  self.assertEqual(grade_request('https://doubleclick.net/x')['grade'],'reported')
  self.assertEqual(grade_request('https://e.example/?utm_source=x')['grade'],'belief')
  self.assertEqual(grade_request('https://e.example/')['grade'],'clean')
  self.assertEqual(grade_request('https://evil.example/',['evil.example'])['grade'],'proven')
 def test_garden(self):
  now=1000000000000
  self.assertGreaterEqual(plant_health({'lastAccessed':now,'pinned':True},now)['health'],90)
  self.assertLess(plant_health({'lastAccessed':now-86400000,'weeds':5},now)['health'],35)
  self.assertEqual(garden_score([],now)['score'],100)
 def test_dup_plan(self):
  now=1000000000000; tabs=[{'id':1,'url':'https://a.example/#x','lastAccessed':now-86400000},{'id':2,'url':'https://a.example/','lastAccessed':now}]
  self.assertEqual(len(duplicates(tabs)),1); self.assertEqual(focus_plan(tabs,now)['snooze'],1)
 def test_gates(self):
  r=handle('run wave56'); self.assertFalse(any(r['gates'].values())); self.assertIsNone(handle('hello'))
if __name__=='__main__': unittest.main()

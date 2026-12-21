import unittest
from episode_offsets import first_alerts, summarize

class TestEpisodes(unittest.TestCase):
    def test_repeat_and_miss(self):
        self.assertEqual(summarize([0,1,1,1,0,1,1,0],[0,0,1,1,0,0,0,0]),
                        dict(episodes=2,detected=1,missed=1,mean_offset_windows=1,offsets=[1,None]))
    def test_no_episode(self):
        self.assertEqual(first_alerts([0,0],[1,0]),[])
    def test_all_missed(self):
        self.assertIsNone(summarize([1,1],[0,0])['mean_offset_windows'])
    def test_last_row(self):
        self.assertEqual(first_alerts([1,0,1,1],[1,0,0,1]),[0,1])
    def test_multiple_flags(self):
        self.assertEqual(first_alerts([1,1,1],[1,1,1]),[0])
    def test_bad_sizes(self):
        with self.assertRaises(ValueError): first_alerts([0],[0,1])
    def test_bad_value(self):
        with self.assertRaises(ValueError): first_alerts([1],[2])

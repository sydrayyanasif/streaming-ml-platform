import unittest

import experiment as e
import pandas as pd


class Tests(unittest.TestCase):
    def test_filter(self):
        frame = pd.DataFrame(
            dict(
                miles=[-1, 1], people=[1, 2], fare=[10, 20], minutes=[4, 5], hour=[3, 4]
            )
        )
        self.assertEqual(e.valid(frame).tolist(), [False, True])

    def test_warmup(self):
        frame = pd.DataFrame(
            dict(
                miles=[1] * 6,
                people=[1] * 6,
                fare=[10] * 6,
                minutes=[4] * 6,
                hour=[4] * 6,
            )
        )
        with e.sqlite3.connect(":memory:") as db:
            self.assertEqual(e.replay(frame, db, 2)["count"].sum(), 4)

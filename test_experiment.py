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

    def test_atomic_replay(self):
        from unittest.mock import patch

        frame = pd.DataFrame(
            {"miles": [1] * 6, "people": 1, "fare": 10, "minutes": 4, "hour": 4}
        )
        with e.sqlite3.connect(":memory:") as db:
            e.replay(frame, db, 2)

            def rows():
                return db.execute("select * from events order by id").fetchall()

            saved = rows()
            duplicate = frame.copy()
            duplicate.index = [0, 1, 2, 2, 3, 4]
            with self.assertRaisesRegex(ValueError, "unique"):
                e.replay(duplicate, db, 2)
            with self.assertRaises(ValueError):
                e.replay(frame.iloc[:2], db, 2)
            with patch.object(
                e.SGDRegressor,
                "predict",
                side_effect=[e.np.array([2.0, 3.0]), RuntimeError("interrupt")],
            ):
                with self.assertRaisesRegex(RuntimeError, "interrupt"):
                    e.replay(frame, db, 2)
            self.assertEqual(saved, rows())
            e.replay(frame.iloc[:4], db, 2)
            self.assertEqual(len(rows()), 2)

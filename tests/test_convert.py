import tempfile
import unittest
from pathlib import Path

from spotify_slsk.convert import read_csv


class CsvTests(unittest.TestCase):
    def read(self, header, row):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "pl.csv"
            f.write_text(header + "\n" + row + "\n", encoding="utf-8")
            return list(read_csv(f))

    def test_current_exportify_duration_column(self):
        t = self.read('"Track Name","Artist Name(s)","Album Name","Track Duration (ms)"',
                      '"Lush Life","Zara Larsson","So Good","202000"')[0]
        self.assertEqual((t["artist"], t["album"], t["duration_s"]), ("Zara Larsson", "So Good", 202))

    def test_older_duration_column_and_missing(self):
        old = self.read('"Track Name","Artist Name(s)","Duration (ms)"', '"Lush Life","Zara Larsson","202000"')[0]
        self.assertEqual(old["duration_s"], 202)
        none = self.read('"Track Name","Artist Name(s)"', '"Lush Life","Zara Larsson"')[0]
        self.assertEqual(none["duration_s"], 0)


if __name__ == "__main__":
    unittest.main()

import unittest

from spotify_slsk.matching import Prefs, best_match, score

T = {"artist": "Zara Larsson", "title": "Lush Life", "album": "So Good", "duration_s": 202}
P = Prefs()


def item(path, **kw):
    d = {"file_path": path, "extension": path.rsplit(".", 1)[-1], "file_attributes": {"1": 202},
         "free_upload_slots": True, "queue_position": 0, "upload_speed": 0}
    d.update(kw)
    return d


class ScoreTests(unittest.TestCase):
    def test_rejects_wrong_title(self):
        self.assertIsNone(score(item("Zara Larsson\\So Good\\Ain't My Fault.flac"), T, P))

    def test_rejects_wrong_duration(self):
        self.assertIsNone(score(item("Zara Larsson\\So Good\\Lush Life.flac", file_attributes={"1": 260}), T, P))

    def test_rejects_low_bitrate_mp3(self):
        self.assertIsNone(score(item("Zara Larsson\\Lush Life.mp3", file_attributes={"0": 128, "1": 202}), T, P))

    def test_prefers_album_over_compilation(self):
        a = item("share\\Zara Larsson\\So Good\\02 Lush Life.flac")
        b = item("VA-Bravo_The_Hits_2015\\106-zara_larsson-lush_life.flac")
        self.assertEqual(best_match([b, a], T, P)[1], 1)

    def test_flac_beats_mp3(self):
        a = item("Zara Larsson\\Lush Life.mp3", file_attributes={"0": 320, "1": 202})
        b = item("Zara Larsson\\Lush Life.flac")
        self.assertEqual(best_match([a, b], T, P)[1], 1)


    def test_extended_mix_penalised(self):
        a = item("Zara Larsson\\Lush Life (Extended Mix).flac")
        b = item("Zara Larsson\\So Good\\Lush Life.flac")
        self.assertEqual(best_match([a, b], T, P)[1], 1)

    def test_query_title_strips_features(self):
        from spotify_slsk.matching import query_title
        self.assertEqual(query_title("Rain On Me (with Ariana Grande)"), "Rain On Me")
        self.assertEqual(query_title("(Intro)"), "Intro")


    def test_alt_version_detection(self):
        from spotify_slsk.matching import is_alt_version
        self.assertTrue(is_alt_version("Break Free (Extended Mix).flac", "Break Free"))
        self.assertFalse(is_alt_version("Levels - Radio Edit.flac", "Levels - Radio Edit"))
        self.assertFalse(is_alt_version("Break Free.flac", "Break Free"))


    def test_norm_folds_accents_and_initialisms(self):
        from spotify_slsk.matching import norm
        self.assertEqual(norm("JA\u0178-Z"), norm("Jay-Z"))
        self.assertEqual(norm("Beyonc\u00e9"), ["beyonce"])
        self.assertEqual(norm("The Notorious B.I.G."), norm("The Notorious BIG"))
        self.assertEqual(norm("Dr. Dre"), ["dr", "dre"])

    def test_accented_artist_matches_plain_path(self):
        t = {"artist": "JA\u0178-Z", "title": "Big Pimpin'", "album": "", "duration_s": 0}
        self.assertIsNotNone(score(item("Jay-Z\\Vol. 3\\Big Pimpin.flac", file_attributes={}), t, P))


    def test_describe(self):
        from spotify_slsk.matching import describe
        self.assertEqual(describe(item("a\\b.mp3", file_attributes={"0": 320, "1": 238})), "MP3 320k 3:58")
        self.assertEqual(describe(item("a\\b.flac", file_attributes={})), "FLAC")


    def test_exclude_users(self):
        a = dict(item("share\\Zara Larsson\\So Good\\Lush Life.flac"), username="flaky")
        b = dict(item("other\\Zara Larsson\\Lush Life.flac"), username="ok", free_upload_slots=False)
        self.assertEqual(best_match([a, b], T, P)[2]["username"], "flaky")
        self.assertEqual(best_match([a, b], T, P, exclude_users={"flaky"})[2]["username"], "ok")


    def test_locked_results_rejected(self):
        self.assertIsNone(score(item("Zara Larsson\\So Good\\Lush Life.flac", is_private=True), T, P))
        self.assertIsNotNone(score(item("Zara Larsson\\So Good\\Lush Life.flac", is_private=False), T, P))


if __name__ == "__main__":
    unittest.main()

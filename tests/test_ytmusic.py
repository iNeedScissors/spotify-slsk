import unittest

from spotify_slsk.ytmusic import clean_video_title, playlist_id, to_track


def entry(**kw):
    d = {"title": "Poker Face", "artists": [{"name": "Lady Gaga", "id": "x"}], "album": {"name": "The Fame"},
         "duration_seconds": 238, "videoType": "MUSIC_VIDEO_TYPE_ATV"}
    d.update(kw)
    return d


class PlaylistIdTests(unittest.TestCase):
    def test_urls(self):
        self.assertEqual(playlist_id("https://music.youtube.com/playlist?list=PLabc123_-XYZ"), "PLabc123_-XYZ")
        self.assertEqual(playlist_id("https://www.youtube.com/watch?v=abc&list=PLabc123_-XYZ"), "PLabc123_-XYZ")
        self.assertIsNone(playlist_id("https://music.youtube.com/watch?v=abc"))

    def test_bare_ids_and_non_ids(self):
        self.assertEqual(playlist_id("PLabc123_-XYZ"), "PLabc123_-XYZ")
        self.assertEqual(playlist_id("LM"), "LM")
        self.assertIsNone(playlist_id("playlist.csv"))
        self.assertIsNone(playlist_id("short"))


class ToTrackTests(unittest.TestCase):
    def test_album_track_keeps_duration(self):
        t = to_track(entry(), "Mix")
        self.assertEqual((t["artist"], t["title"], t["album"], t["duration_s"], t["playlist"]),
                         ("Lady Gaga", "Poker Face", "The Fame", 238, "Mix"))

    def test_video_is_cleaned_and_duration_ignored(self):
        t = to_track(entry(title="Lady Gaga - Poker Face (Official Video)", album=None,
                           videoType="MUSIC_VIDEO_TYPE_OMV"), "Mix")
        self.assertEqual((t["title"], t["album"], t["duration_s"]), ("Poker Face", "", 0))

    def test_topic_suffix_and_multiple_artists(self):
        t = to_track(entry(artists=[{"name": "Lady Gaga - Topic"}, {"name": "Beyonce"}]), "Mix")
        self.assertEqual((t["artist"], t["artists"]), ("Lady Gaga", ["Lady Gaga", "Beyonce"]))

    def test_unavailable_entries_skipped(self):
        self.assertIsNone(to_track(entry(artists=None), "Mix"))
        self.assertIsNone(to_track(entry(title=""), "Mix"))

    def test_clean_title_keeps_meaningful_parentheses(self):
        self.assertEqual(clean_video_title("Levels (Radio Edit)", "Avicii"), "Levels (Radio Edit)")
        self.assertEqual(clean_video_title("Avicii - Levels [Lyrics]", "Avicii"), "Levels")


if __name__ == "__main__":
    unittest.main()

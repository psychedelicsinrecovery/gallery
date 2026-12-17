#!/usr/bin/env python3
"""Checks for tools/build_manifest.py: a photo shows only with a recorded yes.

    python3 -I tools/test_build_manifest.py

Zero dependencies. Every check builds a small gallery in a temporary folder from tiny made-up image files
(a few bytes each, no picture of anyone) and reads what the builder decided.
"""
import contextlib, datetime, io, json, os, struct, sys, tempfile, unittest

sys.dont_write_bytecode = True  # leave no __pycache__ behind in the repository
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_manifest as bm  # noqa: E402

TODAY = datetime.date.today().isoformat()
TOMORROW = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
YES = {"confirmedBy": "a trusted servant", "on": TODAY}


def tiff(orientation=1, gps=False):
    entries = [(0x0112, 3, 1, struct.pack("<HH", orientation, 0))]
    if gps:
        entries.append((0x8825, 4, 1, struct.pack("<I", 8 + 2 + 12 * 2 + 4)))
    ifd0 = struct.pack("<H", len(entries)) + b"".join(struct.pack("<HHI", t, k, n) + v for t, k, n, v in entries)
    ifd0 += struct.pack("<I", 0)
    out = b"II*\x00" + struct.pack("<I", 8) + ifd0
    if gps:
        out += struct.pack("<H", 1) + struct.pack("<HHI", 0x0002, 5, 3) + struct.pack("<I", 0) + struct.pack("<I", 0)
    return out


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def jpeg(w=600, h=400, orientation=1, gps=False, exif=True):
    out = b"\xff\xd8"
    if exif:
        block = b"Exif\x00\x00" + tiff(orientation, gps)
        out += b"\xff\xe1" + struct.pack(">H", len(block) + 2) + block
    out += b"\xff\xc0" + struct.pack(">HBHHB", 11, 8, h, w, 1) + b"\x01\x11\x00"
    return out + b"\xff\xd9"


class Gallery:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.album = os.path.join(self.root, "assets", "albums", "gathering")
        os.makedirs(self.album)
        self.write("photos.json", {"albums": []})

    def write(self, rel, data):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb" if isinstance(data, bytes) else "w") as f:
            if isinstance(data, bytes):
                f.write(data)
            else:
                json.dump(data, f)

    def photo(self, name, entry=None, **kw):
        self.write(f"assets/albums/gathering/{name}", jpeg(**kw))
        if entry is not None:
            words = self.words()
            words[name] = entry
            self.write("assets/albums/gathering/_photos.json", words)

    def words(self):
        p = os.path.join(self.album, "_photos.json")
        return json.loads(read(p)) if os.path.exists(p) else {}

    def run(self, *args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = bm.main(["--root", self.root, *args])
        return code, buf.getvalue()

    def shown(self):
        m = json.loads(read(os.path.join(self.root, "photos.json")))
        return {p["src"].split("/")[-1]: p for a in m["albums"] for p in a["photos"]}


class TheGate(unittest.TestCase):
    def setUp(self):
        self.g = Gallery()

    def tearDown(self):
        self.g.tmp.cleanup()

    def test_a_photo_with_no_entry_waits(self):
        self.g.photo("01-opening.jpg")
        code, out = self.g.run()
        self.assertEqual(code, 0)
        self.assertEqual(self.g.shown(), {})
        self.assertIn("waits: assets/albums/gathering/01-opening.jpg: no entry in _photos.json", out)

    def test_a_photo_with_no_yes_waits(self):
        self.g.photo("01-opening.jpg", {"title": "Opening", "alt": "A room of chairs", "consent": None})
        _, out = self.g.run()
        self.assertEqual(self.g.shown(), {})
        self.assertIn("no recorded yes", out)

    def test_a_yes_must_say_who_and_when(self):
        self.g.photo("01.jpg", {"alt": "x", "consent": {"on": TODAY}})
        self.g.photo("02.jpg", {"alt": "x", "consent": {"confirmedBy": "<who confirmed it>", "on": TODAY}})
        self.g.photo("03.jpg", {"alt": "x", "consent": {"confirmedBy": "a trusted servant", "on": "YYYY-MM-DD"}})
        self.g.photo("04.jpg", {"alt": "x", "consent": {"confirmedBy": "a trusted servant", "on": TOMORROW}})
        self.g.photo("05.jpg", {"alt": "x", "consent": {"confirmedBy": "a trusted servant", "on": "2026-02-30"}})
        self.g.photo("06.jpg", {"alt": "x", "consent": True})
        _, out = self.g.run()
        self.assertEqual(self.g.shown(), {})
        self.assertEqual(out.count("waits:"), 6)

    def test_a_photo_needs_alt_text(self):
        self.g.photo("01.jpg", {"title": "Opening", "consent": YES})
        _, out = self.g.run()
        self.assertEqual(self.g.shown(), {})
        self.assertIn("no alt text", out)

    def test_a_photo_with_a_yes_and_alt_text_shows(self):
        self.g.photo("01-photo-by-maria-r.jpg", {"title": "Opening", "alt": "A circle of chairs", "consent": YES})
        code, out = self.g.run()
        p = self.g.shown()["01-photo-by-maria-r.jpg"]
        self.assertEqual((p["caption"], p["alt"], p["credit"]), ("Opening", "A circle of chairs", "Maria R."))
        self.assertEqual(p["consent"], YES)
        self.assertEqual((p["w"], p["h"]), (600, 400))
        self.assertIn("1 photo(s) shown, 0 waiting", out)

    def test_a_photo_that_carries_its_location_waits(self):
        self.g.photo("01.jpg", {"alt": "x", "consent": YES}, gps=True)
        _, out = self.g.run()
        self.assertEqual(self.g.shown(), {})
        self.assertIn("location", out)

    def test_a_thumbnail_that_carries_a_location_holds_its_photo_back(self):
        self.g.photo("01.jpg", {"alt": "x", "consent": YES})
        self.g.write("assets/albums/gathering/thumbs/01.jpg", jpeg(gps=True))
        self.g.run()
        self.assertEqual(self.g.shown(), {})

    def test_a_small_copy_that_carries_a_location_holds_its_photo_back(self):
        self.g.photo("01.jpg", {"alt": "x", "consent": YES})
        self.g.write("assets/albums/gathering/small/01.jpg", jpeg(w=300, h=200, gps=True))
        _, out = self.g.run()
        self.assertEqual(self.g.shown(), {})
        self.assertIn("location", out)

    def test_the_small_copy_and_its_width_are_listed_and_staged(self):
        self.g.photo("01.jpg", {"alt": "x", "consent": YES}, w=2000, h=1500)
        self.g.write("assets/albums/gathering/thumbs/01.jpg", jpeg(w=1200, h=900))
        self.g.write("assets/albums/gathering/small/01.jpg", jpeg(w=600, h=450))
        self.g.write("assets/albums/gathering/small/02.jpg", jpeg(w=600, h=450))  # its photo has no yes
        self.g.photo("02.jpg")
        out = os.path.join(self.g.root, "_site")
        self.g.run("--stage", out)
        p = self.g.shown()["01.jpg"]
        self.assertEqual((p["small"], p["smallW"], p["thumbW"]),
                         ("assets/albums/gathering/small/01.jpg", 600, 1200))
        staged = {os.path.relpath(os.path.join(dp, f), out) for dp, _, fs in os.walk(out) for f in fs}
        self.assertIn("assets/albums/gathering/small/01.jpg", staged)
        self.assertNotIn("assets/albums/gathering/small/02.jpg", staged)

    def test_a_chapter_name_goes_with_its_photo(self):
        self.g.photo("01.jpg", {"alt": "x", "consent": YES, "group": "Outdoors"})
        self.g.photo("02.jpg", {"alt": "y", "consent": YES})
        self.g.run()
        self.assertEqual(self.g.shown()["01.jpg"]["group"], "Outdoors")
        self.assertNotIn("group", self.g.shown()["02.jpg"])

    def test_a_phone_photo_on_its_side_is_measured_upright(self):
        self.g.photo("01.jpg", {"alt": "x", "consent": YES}, w=600, h=400, orientation=6)
        self.g.run()
        p = self.g.shown()["01.jpg"]
        self.assertEqual((p["w"], p["h"]), (400, 600))

    def test_hidden_comes_down_and_does_not_fail_the_check(self):
        self.g.photo("01.jpg", {"alt": "x", "consent": YES, "hidden": True})
        code, out = self.g.run("--check")
        self.assertEqual(code, 0)
        self.assertIn("hidden: assets/albums/gathering/01.jpg", out)

    def test_the_check_fails_while_a_photo_waits_and_writes_nothing(self):
        self.g.photo("01.jpg")
        before = read(os.path.join(self.g.root, "photos.json"))
        code, out = self.g.run("--check")
        self.assertEqual(code, 1)
        self.assertIn("Check failed", out)
        self.assertEqual(read(os.path.join(self.g.root, "photos.json")), before)

    def test_draft_adds_empty_entries_and_never_a_yes(self):
        self.g.photo("01-photo-by-maria-r.jpg")
        self.g.photo("02.jpg", {"title": "Kept as written", "alt": "y", "consent": None})
        self.g.run("--draft")
        words = self.g.words()
        self.assertEqual(words["01-photo-by-maria-r.jpg"],
                         {"title": "Photo by maria r", "credit": "Maria R.", "alt": "", "consent": None})
        self.assertEqual(words["02.jpg"]["title"], "Kept as written")
        self.assertEqual(self.g.shown(), {})

    def test_the_stage_leaves_out_the_files_of_photos_that_wait(self):
        self.g.photo("01.jpg", {"alt": "x", "consent": YES})
        self.g.photo("02.jpg")
        self.g.write("assets/albums/gathering/thumbs/01.jpg", jpeg(w=300, h=200))
        self.g.write("index.html", b"<!doctype html>")
        out = os.path.join(self.g.root, "_site")
        self.g.run("--stage", out)
        staged = {os.path.relpath(os.path.join(dp, f), out) for dp, _, fs in os.walk(out) for f in fs}
        self.assertIn("assets/albums/gathering/01.jpg", staged)
        self.assertIn("assets/albums/gathering/thumbs/01.jpg", staged)
        self.assertNotIn("assets/albums/gathering/02.jpg", staged)
        self.assertIn("index.html", staged)
        self.assertIn("photos.json", staged)

    def test_a_hand_written_album_meets_the_same_gate(self):
        self.g.write("photos.json", {"albums": [{"id": "elsewhere", "title": "Elsewhere", "photos": [
            {"src": "https://example.org/a.jpg", "caption": "No yes"},
            {"src": "https://example.org/b.jpg", "caption": "With a yes", "alt": "x", "consent": YES},
        ]}]})
        self.g.run()
        self.assertEqual(sorted(self.g.shown()), ["b.jpg"])


if __name__ == "__main__":
    unittest.main(verbosity=1)

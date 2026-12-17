#!/usr/bin/env python3
"""Build photos.json by scanning assets/albums/. A photo shows only with a recorded yes.

Zero dependencies. Run from the repo root:

    python3 tools/build_manifest.py              write photos.json; list every photo that waits, and why
    python3 tools/build_manifest.py --draft      also add an empty entry to each album's _photos.json for every
                                                 photo that has none (title and credit from the file name; the
                                                 alt text and the yes are left for a person to write)
    python3 tools/build_manifest.py --check      write nothing; exit 1 if any photo waits (pull requests use this)
    python3 tools/build_manifest.py --stage DIR  write photos.json, then copy the site into DIR without the files
                                                 of any photo that waits (the deploy publishes DIR)

Conventions (the full note for trusted servants: assets/README.md)
-----------------------------------------------------------------
assets/albums/<album-id>/<files...>      photos, in filename order (use 01-, 02- ... prefixes)
assets/albums/<album-id>/thumbs/<file>   optional smaller copy of the same photo, same file name
assets/albums/<album-id>/small/<file>    optional smallest copy (for phones), same file name; the grid offers it
                                         beside the thumbnail and the browser takes the size it needs
assets/albums/<album-id>/_meta.json      optional album details: title, when, place, pixieset, emptyTitle, emptyBody
assets/albums/<album-id>/_photos.json    the words that go with each photo, keyed by file name:
    {
      "01-opening-ceremony.jpg": {
        "title": "Opening ceremony",
        "credit": "Maria R.",
        "alt": "What the photo shows, for someone who cannot see it",
        "consent": { "confirmedBy": "who confirmed the yes", "on": "YYYY-MM-DD" },
        "group": "optional: a chapter of the album; the grid gives each new one a heading"
      }
    }

A photo is shown only when ALL of these hold; otherwise it waits, unseen, and the script says why:
  - it has an entry in _photos.json
  - its "consent" names who confirmed it ("confirmedBy") and the day ("on", a real date, not in the future)
  - it has alt text
  - the file (and its thumbnail and small copy) carries no location (GPS) data
  - it is not marked "hidden": true (the quickest way to take a photo down; see assets/README.md)
"""
import datetime, json, os, re, shutil, struct, sys

HERE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


# ── reading the file itself ─────────────────────────────────────────────────────────────────────────────────────────

def read_head(path, n=512 * 1024):
    with open(path, "rb") as f:
        return f.read(n)


def exif_block(data):
    """The TIFF block of a photo's EXIF data, or None. JPEG (APP1), PNG (eXIf) and WebP (EXIF)."""
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 4 <= len(data):
            if data[i] != 0xFF:
                return None
            marker = data[i + 1]
            if marker == 0xDA or marker == 0xD9:          # start of the picture itself: no more metadata
                return None
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            seg_len = struct.unpack(">H", data[i + 2:i + 4])[0]
            payload = data[i + 4:i + 2 + seg_len]
            if marker == 0xE1 and payload[:6] == b"Exif\x00\x00":
                return payload[6:]
            i += 2 + seg_len
        return None
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        i = 8
        while i + 8 <= len(data):
            length, kind = struct.unpack(">I4s", data[i:i + 8])
            if kind == b"eXIf":
                return data[i + 8:i + 8 + length]
            if kind in (b"IDAT", b"IEND"):
                return None
            i += 12 + length
        return None
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        i = 12
        while i + 8 <= len(data):
            kind, length = struct.unpack("<4sI", data[i:i + 8])
            if kind == b"EXIF":
                block = data[i + 8:i + 8 + length]
                return block[6:] if block[:6] == b"Exif\x00\x00" else block
            i += 8 + length + (length & 1)
        return None
    return None


def exif_facts(data):
    """(orientation, has_location) from the EXIF block. Raises ValueError when the block cannot be read."""
    t = exif_block(data)
    if not t:
        return 1, False
    if t[:2] == b"II":
        e = "<"
    elif t[:2] == b"MM":
        e = ">"
    else:
        raise ValueError("unreadable EXIF")

    def ifd(offset):
        if offset <= 0 or offset + 2 > len(t):
            raise ValueError("unreadable EXIF")
        count = struct.unpack(e + "H", t[offset:offset + 2])[0]
        tags = {}
        for k in range(count):
            p = offset + 2 + 12 * k
            if p + 12 > len(t):
                raise ValueError("unreadable EXIF")
            tag, kind, _n = struct.unpack(e + "HHI", t[p:p + 8])
            tags[tag] = (kind, t[p + 8:p + 12])
        return tags

    ifd0 = ifd(struct.unpack(e + "I", t[4:8])[0])
    orientation = 1
    if 0x0112 in ifd0:
        orientation = struct.unpack(e + "H", ifd0[0x0112][1][:2])[0]
    has_location = False
    if 0x8825 in ifd0:                                     # the GPS block: any latitude or longitude in it
        gps = ifd(struct.unpack(e + "I", ifd0[0x8825][1])[0])
        has_location = any(tag in gps for tag in (0x0002, 0x0004))
    return orientation, has_location


def dimensions(data):
    try:
        if data[:2] == b"\xff\xd8":                        # JPEG: scan for SOF
            i = 2
            while i < len(data) - 9:
                if data[i] != 0xFF:
                    i += 1
                    continue
                marker = data[i + 1]
                if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    h, w = struct.unpack(">HH", data[i + 5:i + 9])
                    return w, h
                if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                    i += 2
                else:
                    i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
        elif data[:8] == b"\x89PNG\r\n\x1a\n":              # PNG: IHDR
            w, h = struct.unpack(">II", data[16:24])
            return w, h
    except Exception:
        pass
    return None


def look_at(path):
    """(width, height, problem) for one image file; problem is None when the file may be published."""
    data = read_head(path)
    try:
        orientation, has_location = exif_facts(data)
    except Exception:
        return None, None, "its EXIF data could not be read (export it again)"
    if has_location:
        return None, None, "it still carries its location (GPS); remove it and export again"
    wh = dimensions(data)
    if not wh:
        return None, None, None
    w, h = wh
    if orientation in (5, 6, 7, 8):                        # a phone photo stored on its side: the page shows it upright
        w, h = h, w
    return w, h, None


# ── the words that go with a photo ──────────────────────────────────────────────────────────────────────────────────

def tidy(name):
    s = re.sub(r"^\d+[-_ ]*", "", name)
    s = re.sub(r"\.(jpe?g|png|webp|gif)$", "", s, flags=re.I)
    s = s.replace("_", " ").replace("-", " ").strip()
    return s[0].upper() + s[1:] if s else ""


def credit_of(caption):
    m = re.search(r"photo by ([A-Za-z]+ [A-Za-z])\b", caption, re.I)
    return (m.group(1).title() + ".") if m else None


def text(v):
    return v.strip() if isinstance(v, str) else ""


def yes_of(entry, today):
    """The recorded yes, as {"confirmedBy", "on"}, or (None, why not)."""
    c = entry.get("consent") if isinstance(entry, dict) else None
    if not isinstance(c, dict):
        return None, "no recorded yes (consent)"
    who, on = text(c.get("confirmedBy")), text(c.get("on"))
    if not who or who.startswith("<"):
        return None, "its consent does not say who confirmed it (confirmedBy)"
    if not DATE.match(on):
        return None, "its consent has no date (on: YYYY-MM-DD)"
    try:
        day = datetime.date.fromisoformat(on)
    except ValueError:
        return None, "its consent date is not a real date"
    if day > today:
        return None, "its consent date is in the future"
    return {"confirmedBy": who, "on": on}, None


def load_json(path, what):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError as e:
            sys.exit(f"{what}: {os.path.relpath(path)} is not valid JSON ({e}). Nothing was written.")
    if not isinstance(data, dict):
        sys.exit(f"{what}: {os.path.relpath(path)} must hold one {{ ... }} object. Nothing was written.")
    return data


# ── building ────────────────────────────────────────────────────────────────────────────────────────────────────────

def build(root, draft=False, today=None):
    """Return (manifest, shown_files, waiting, hidden, notes, drafts)."""
    today = today or datetime.date.today()
    albums_dir = os.path.join(root, "assets", "albums")
    manifest = load_json(os.path.join(root, "photos.json"), "photos.json") or {"albums": []}
    prev = {a.get("id"): a for a in manifest.get("albums", []) if isinstance(a, dict)}
    albums, shown_files, waiting, hidden, notes, drafts = [], set(), [], [], [], {}

    def gate(rel, entry, problem):
        """The photo's manifest record, or None (and the reason is recorded)."""
        if entry.get("hidden") is True:
            hidden.append(rel)
            return None
        if problem:
            waiting.append((rel, problem))
            return None
        yes, why = yes_of(entry, today)
        if not yes:
            waiting.append((rel, why))
            return None
        if not text(entry.get("alt")):
            waiting.append((rel, "no alt text"))
            return None
        return yes

    if os.path.isdir(albums_dir):
        for album_id in sorted(os.listdir(albums_dir)):
            d = os.path.join(albums_dir, album_id)
            if not os.path.isdir(d):
                continue
            meta = load_json(os.path.join(d, "_meta.json"), album_id)
            words_path = os.path.join(d, "_photos.json")
            words = load_json(words_path, album_id)
            files = [fn for fn in sorted(os.listdir(d))
                     if os.path.isfile(os.path.join(d, fn)) and os.path.splitext(fn)[1].lower() in IMG_EXT]
            for name in words:
                if name not in files:
                    notes.append(f"{album_id}/_photos.json names {name}, but there is no such file in the album")
            photos = []
            for fn in files:
                rel = f"assets/albums/{album_id}/{fn}"
                base = os.path.splitext(fn)[0]
                entry = words.get(fn)
                if not isinstance(entry, dict):
                    if draft:
                        guess = tidy(base)
                        drafts.setdefault(words_path, {})[fn] = {
                            "title": guess, "credit": credit_of(guess) or "", "alt": "", "consent": None,
                        }
                    waiting.append((rel, "no entry in _photos.json"))
                    continue
                w, h, problem = look_at(os.path.join(d, fn))
                thumb_rel, thumb_w = rel, None
                thumb_path = os.path.join(d, "thumbs", fn)
                if os.path.isfile(thumb_path):
                    thumb_rel = f"assets/albums/{album_id}/thumbs/{fn}"
                    thumb_w, _, thumb_problem = look_at(thumb_path)
                    problem = problem or thumb_problem
                small_rel, small_w = None, None
                small_path = os.path.join(d, "small", fn)
                if os.path.isfile(small_path):
                    small_w, _, small_problem = look_at(small_path)
                    problem = problem or small_problem
                    if small_w:
                        small_rel = f"assets/albums/{album_id}/small/{fn}"
                yes = gate(rel, entry, problem)
                if not yes:
                    continue
                title = text(entry.get("title")) or tidy(base)
                credit = text(entry.get("credit")) or credit_of(tidy(base))
                photos.append({
                    "src": rel,
                    "thumb": thumb_rel,
                    "caption": title,
                    **({"credit": credit} if credit else {}),
                    "alt": text(entry.get("alt")),
                    **({"w": w, "h": h} if w else {}),
                    **({"thumbW": thumb_w} if thumb_w and thumb_rel != rel else {}),
                    **({"small": small_rel, "smallW": small_w} if small_rel else {}),
                    **({"group": text(entry.get("group"))} if text(entry.get("group")) else {}),
                    "consent": yes,
                })
                shown_files.update({rel, thumb_rel} | ({small_rel} if small_rel else set()))
            old = prev.get(album_id, {})
            a = {
                "id": album_id,
                "title": meta.get("title") or old.get("title") or tidy(album_id) or album_id,
                "when": meta.get("when") or old.get("when", ""),
                "place": meta.get("place") or old.get("place", ""),
                "photos": photos,
            }
            for k in ("pixieset", "emptyTitle", "emptyBody", "icon", "featured", "astro"):
                if k in meta:
                    a[k] = meta[k]
            for k, v in old.items():          # keep any hand-written keys not covered above
                a.setdefault(k, v)
            albums.append(a)
    # Hand-maintained albums with no folder yet (e.g. placeholders with Pixieset links) are kept, and every photo
    # in them meets the same gate.
    for aid, a in prev.items():
        if aid in {x["id"] for x in albums} or a.get("photos") is None:
            continue
        kept = []
        for p in a.get("photos") or []:
            if not isinstance(p, dict):
                continue
            rel = text(p.get("src")) or "(a photo with no src)"
            local = os.path.join(root, rel)
            problem = look_at(local)[2] if rel.startswith("assets/") and os.path.isfile(local) else None
            yes = gate(rel, p, problem)
            if yes:
                kept.append({**p, "consent": yes})
                shown_files.update({rel, text(p.get("thumb")) or rel})
        albums.append({**a, "photos": kept})
    return {"albums": albums}, shown_files, waiting, hidden, notes, drafts


def write_drafts(drafts):
    for path, new in drafts.items():
        current = load_json(path, "draft")
        merged = {**current}
        for name in sorted(new):
            merged.setdefault(name, new[name])  # never touches an entry a person wrote
        merged = {k: merged[k] for k in sorted(merged)}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(merged, f, indent=2, ensure_ascii=False)
            f.write("\n")
        print(f"Drafted {len(new)} entr{'y' if len(new) == 1 else 'ies'} in {os.path.relpath(path)}: "
              "write each one's alt text; the yes is recorded by whoever confirms it.")


def stage(root, out, shown_files):
    """Copy the site into `out`, leaving out the files of every photo that is not shown."""
    out = os.path.abspath(out)
    albums = os.path.join(root, "assets", "albums") + os.sep
    copied = left = 0
    for dp, dn, fn in os.walk(root):
        if os.path.abspath(dp) == out or os.path.abspath(dp).startswith(out + os.sep):
            dn[:] = []
            continue
        if os.path.abspath(dp) == os.path.abspath(root):
            dn[:] = [x for x in dn if x not in (".git", ".github") and os.path.join(root, x) != out]
        for name in fn:
            src = os.path.join(dp, name)
            rel = os.path.relpath(src, root).replace(os.sep, "/")
            if rel == ".git" or name in (".DS_Store", "Thumbs.db") or "__pycache__" in rel.split("/"):
                continue
            if src.startswith(albums) and os.path.splitext(name)[1].lower() in IMG_EXT and rel not in shown_files:
                left += 1
                continue
            dst = os.path.join(out, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            copied += 1
    print(f"Staged {copied} file(s) in {out}; left out {left} photo file(s) that are not shown.")


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    root, out, draft, check = HERE_ROOT, None, False, False
    while args:
        a = args.pop(0)
        if a == "--draft":
            draft = True
        elif a == "--check":
            check = True
        elif a == "--stage" and args:
            out = args.pop(0)
        elif a == "--root" and args:
            root = os.path.abspath(args.pop(0))
        else:
            print(__doc__)
            return 2
    manifest, shown_files, waiting, hidden, notes, drafts = build(root, draft=draft)
    for rel, why in waiting:
        print(f"waits: {rel}: {why}")
    for rel in hidden:
        print(f"hidden: {rel}")
    for n in notes:
        print(f"note: {n}")
    shown = sum(len(a["photos"]) for a in manifest["albums"])
    summary = (f"{len(manifest['albums'])} album(s), {shown} photo(s) shown, {len(waiting)} waiting, "
               f"{len(hidden)} hidden.")
    if check:
        print(("Check failed: " if waiting else "Check passed: ") + summary)
        return 1 if waiting else 0
    if draft and drafts:
        write_drafts(drafts)
    with open(os.path.join(root, "photos.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print("Wrote photos.json with " + summary)
    if out:
        stage(root, out, shown_files)
    return 0


if __name__ == "__main__":
    sys.exit(main())

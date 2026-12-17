# The photo assets

How an album and a photo come into the gallery, for the trusted servant who receives the photos (or the helper
they hand it to). **A photo shows only when its yes is recorded beside it.** Until then it waits, unseen, and the
builder says why.

```
assets/albums/<album-id>/_meta.json              the album: title, dates, place
assets/albums/<album-id>/_photos.json            the words for each photo, and its recorded yes
assets/albums/<album-id>/07-closing-circle.jpg   the photo
assets/albums/<album-id>/thumbs/07-closing-circle.jpg   optional: a smaller copy, same file name
```

## First: this repository is public

Anything committed here can be seen by anyone, straight away, and git keeps it in the history even after the file
is moved or removed. The gallery leaves out a photo that has no recorded yes, but the **file itself is still in the
repository** the moment it is committed. So the order is always: the yes first, then the commit. If you are not
sure about a photo, keep it off GitHub and ask a trusted servant.

## Add an album

1. Make a folder under `assets/albums/` named for the gathering and its year, in lowercase words joined by hyphens:
   `assets/albums/retreat-2027/`. That name is the album's id; it never changes once the album is live.
2. Put a `_meta.json` in it:

   ```json
   {
     "title": "The album's title",
     "when": "Month D-D, YYYY",
     "place": "City, State",
     "emptyTitle": "The album is being gathered"
   }
   ```

   Optional keys: `"featured": true` (the brighter card), `"icon"` (a Phosphor icon name such as `"ph-confetti"`),
   `"astro"` (a link to the gathering's own site), `"pixieset"`, `"emptyBody"`.
3. Build: `python3 tools/build_manifest.py`. The album's card and section appear; until its first photo shows, the
   grid and the circle both say the album is being gathered.

## Add a photo

1. **Make it web-sized.** Long edge 2000 px, JPEG, quality about 80: usually well under 1 MB. On a Mac:

   ```sh
   sips -Z 2000 -s format jpeg -s formatOptions 80 original.jpg --out assets/albums/retreat-2027/07-closing-circle.jpg
   ```

   For a large album, add a thumbnail with the same file name in `thumbs/`, long edge 1200 px. The grid and the
   circle use it; the viewer and Download use the full photo:

   ```sh
   mkdir -p assets/albums/retreat-2027/thumbs
   sips -Z 1200 -s format jpeg -s formatOptions 78 original.jpg --out assets/albums/retreat-2027/thumbs/07-closing-circle.jpg
   ```

   And a small copy with the same file name in `small/`, long edge 600 px. The grid offers it beside the thumbnail
   and each browser takes the smallest one that looks sharp on its screen (often the small one, a third the size):

   ```sh
   mkdir -p assets/albums/retreat-2027/small
   sips -Z 600 -s format jpeg -s formatOptions 76 original.jpg --out assets/albums/retreat-2027/small/07-closing-circle.jpg
   ```

2. **Take the location out.** Phones write where a photo was taken into the file. The builder leaves out any photo
   (or thumbnail) that still carries it. On an iPhone, before sharing: Share, then *Options*, then turn *Location*
   off. On a Mac: in Preview, *Tools*, *Show Inspector*, the *(i)* tab, *GPS*, *Remove Location Info*, then save; or
   in Photos, *File*, *Export*, with *Location Information* unticked. The thumbnail and the small copy are checked
   too.
3. **Name it.** A two-digit number for its place in the album, then a few lowercase words for the moment:
   `07-closing-circle.jpg`. No one's full name in a file name: file names are public too. (The older
   `03-photo-by-maria-r.jpg` form still gives the credit "Maria R.", but the credit now belongs in `_photos.json`.)
4. **Write its words** in the album's `_photos.json`, keyed by the file name. `python3 tools/build_manifest.py --draft`
   writes an empty entry for every photo that has none, with a title and credit guessed from the file name, so you
   only fill in:

   ```json
   {
     "07-closing-circle.jpg": {
       "title": "The closing circle",
       "credit": "Maria R.",
       "alt": "Chairs set out in a wide circle in a meeting room, morning light from tall windows.",
       "consent": { "confirmedBy": "<who confirmed it>", "on": "YYYY-MM-DD" }
     }
   }
   ```

   - `title`: a few words, shown under the photo, on the plaque in the circle and in the viewer.
   - `credit`: who took it, first name and last initial. Shown as "Photo by Maria R.".
   - `alt`: what the photo shows, for someone who cannot see it, in a sentence or two. Describe the moment and the
     place; do not name anyone in it. Required: a photo without alt text waits.
   - `consent`: the recorded yes. `confirmedBy` says who confirmed it, `on` says the day (`YYYY-MM-DD`, not in the
     future). Leave it `null` until the yes is in hand; `--draft` never fills it in. The example above, copied as it
     is, still waits: a name in angle brackets and the letters `YYYY-MM-DD` are not a yes.
   - `group` (optional): a section of the album, such as `"The climb"`. The grid puts a heading above the first
     photo of each new section, so give the photos of one section neighbouring numbers. The grid reads down its
     columns, so sections of a few dozen photos keep the page in order.

   Every album also has a page of its own: `https://psychedelicsinrecovery.github.io/gallery/?album=<album-id>`.
5. **Build and read what it says:**

   ```sh
   python3 tools/build_manifest.py           # writes photos.json; lists every photo that waits, and why
   python3 tools/build_manifest.py --check   # writes nothing; "Check passed" means nothing waits
   python3 -I tools/test_build_manifest.py   # the builder's own checks
   ```

   A line such as `waits: assets/albums/retreat-2027/07-closing-circle.jpg: no recorded yes (consent)` names the
   photo and the reason. Preview the page with `python3 -m http.server 8000` and open http://localhost:8000.
6. **Commit and open a pull request into `main`.** The pull request runs the same check and the builder's checks; a
   red mark there means a photo would wait, not that anything is broken. A person with the role merges, and the
   deploy builds the manifest again and publishes the site in about a minute.

## What stops a photo without a recorded yes

Four places, each on its own, so one mistake does not show a photo:

1. **The builder** (`tools/build_manifest.py`) leaves it out of `photos.json` and prints why: no entry, no recorded
   yes, a yes without a name or a real date, no alt text, or a location still in the file.
2. **The deploy** (`.github/workflows/deploy.yml`) runs the builder itself and publishes a copy of the site without
   the files of any photo that waits, so a waiting photo has no address on the gallery's site either.
3. **The page** (`index.html`) skips any photo in `photos.json` that has no recorded yes, even one typed in by hand.
4. **Pull requests** (`.github/workflows/photos.yml`) run `--check` and the builder's own tests.

What none of them can do: take back a file already committed to this public repository, or know whether a recorded
yes is true. Those stay with the trusted servants.

## Take a photo down

- **At once:** set `"hidden": true` on its entry in `_photos.json` (or take its `consent` back to `null`), commit, and
  let the deploy run. In about a minute the photo is gone from the grid and the circle, and its file from the
  gallery's site.
- **From the repository too:** the file stays in this public repository, and in its history, until a person with the
  role decides how to remove it. Removing it from the history means rewriting the repository's history, which is
  that person's decision, not a helper's.

## What the trusted servants decide

The builder only holds a photo back until a yes is written down. Which yes counts is the fellowship's to say:

1. **Whose yes** a photo needs: everyone who can be recognised in it, the person who took it, or both; and what to
   do about faces in the background of a crowd.
2. **Who may record it** (`confirmedBy`), and whether they are named by first name and last initial or by service
   role.
3. **How a yes is asked for and kept**: in writing or aloud, where the record of it lives (not in this public
   repository), and for how long.
4. **Whether members add photos to this repository themselves** (the walkthrough's browser and terminal paths) or only
   through a trusted servant, since a photo committed here is public at once, shown or not.
5. **Whether one yes may cover several photos.** Today each photo needs its own entry.
6. **How a takedown is done and how fast**, and whether a photo taken down on request is also removed from the
   repository's history.
7. **Whether the location check, the alt-text requirement and the sizes above stay as they are.**
8. **Whether changes under `assets/albums/` need a review** before they merge (branch protection or a CODEOWNERS
   file on `main`).

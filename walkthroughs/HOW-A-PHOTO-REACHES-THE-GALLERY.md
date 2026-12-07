<div align="center">

<img src="../assets/icons/footprints.svg" width="56" height="56" alt="">

# How a photo reaches the gallery

*From a recorded yes to the live page, and what each check does on the way.*

</div>

## <img src="../assets/icons/compass.svg" width="24" height="24" alt=""> TL;DR

1. **A photo shows only when its yes is written beside it.** Until then it waits, and the builder says why.
2. **This repository is public.** A file committed here can be seen by anyone at once, shown in the gallery or not. So the yes comes first, then the commit.
3. **Two workflows stand guard.** `photos.yml` checks every pull request. `deploy.yml` builds the list of photos again and publishes a copy of the site, `_site`, that leaves out the file of any photo still waiting.
4. **One setting has to match.** Under *Settings › Pages*, the source must be **GitHub Actions**. See [The one setting](#the-one-setting-pages-must-publish-from-github-actions).

This page is for the trusted servant who receives photos, the helper they hand it to, and any fellowship that wants a gallery of its own on the same plan. The member-facing guide is the [walkthrough page](https://psychedelicsinrecovery.github.io/gallery/walkthrough.html). The file-by-file reference is [`assets/README.md`](../assets/README.md).

## <img src="../assets/icons/map-pin.svg" width="24" height="24" alt=""> The road, start to finish

| Step | Who | What happens |
|---|---|---|
| 1. The yes | a trusted servant | Permission for the photo is in hand before anything is committed |
| 2. The file | whoever places it | Web-sized, its location removed, named for its place in the album |
| 3. The words | whoever places it | An entry in the album's `_photos.json`: title, credit, alt text and the recorded yes |
| 4. The check at home | whoever places it | `python3 tools/build_manifest.py --check` lists anything that would wait |
| 5. The pull request | whoever places it | `photos.yml` runs the same check and the builder's own tests |
| 6. The merge | a person with the role | A merge commit into `main` |
| 7. The deploy | GitHub | `deploy.yml` builds the list again, stages `_site` and publishes it |
| 8. Live | everyone | About a minute later, at <https://psychedelicsinrecovery.github.io/gallery/> |

## <img src="../assets/icons/sprout.svg" width="24" height="24" alt=""> Steps 1 to 4: place a photo

The examples use an album called `retreat-2027`. Run every command from the top folder of the repository.

1. **Have the yes.** Whose yes a photo needs, and who may record it, is for the trusted servants to say (the list is at the end of `assets/README.md`). If a whole album arrives with permission already given, for example from a photographer's own shared album, the yes is still written beside each photo: who confirmed it, and the day. Today each photo needs its own entry.
2. **Make it web-sized** (long edge 2000 px, JPEG):

   ```sh
   sips -Z 2000 -s format jpeg -s formatOptions 80 original.jpg --out assets/albums/retreat-2027/07-closing-circle.jpg
   ```

3. **Take the location out.** Phones write where a photo was taken into the file, and `sips` keeps it. In Photos on a Mac: *File*, *Export*, with *Location Information* unticked. In Preview: *Tools*, *Show Inspector*, the *(i)* tab, *GPS*, *Remove Location Info*, then save. The builder holds back any photo that still carries it.
4. **Name it:** a two-digit number for its place, then a few lowercase words for the moment, as in `07-closing-circle.jpg`. No one's full name in a file name.
5. **Write its words.** This writes an empty entry for every photo that has none:

   ```sh
   python3 tools/build_manifest.py --draft
   ```

   Then fill in `assets/albums/retreat-2027/_photos.json`:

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

   The example, copied as it is, still waits: a name in angle brackets and the letters `YYYY-MM-DD` are not a yes. `--draft` never fills in `consent`.
6. **Check it at home:**

   ```sh
   python3 tools/build_manifest.py --check   # writes nothing
   python3 -I tools/test_build_manifest.py   # the builder's own checks
   ```

   `Check passed: 1 album(s), 12 photo(s) shown, 0 waiting, 0 hidden.` means every photo will show.

**See exactly what would be published,** before anyone else can:

```sh
python3 tools/build_manifest.py --stage _site
python3 -m http.server 8000 --directory _site
```

Open <http://localhost:8000>, then stop the server with Control-C. `_site` is never committed: `.gitignore` names it.

## <img src="../assets/icons/git-pull-request.svg" width="24" height="24" alt=""> Steps 5 to 8: what the two workflows do

### `photos.yml`: "Photos wait for a recorded yes"

- **When:** on every pull request. It can read the repository and nothing more.
- **What it runs:** the same two commands as step 6 above.
- **A red mark means "not shown yet", not "broken".** Open the run and read the lines that start `waits:`. Each names a photo and the reason.
- **It does not stop a merge by itself.** Whether a red mark must be cleared before merging is a branch rule, and that is for the trusted servants to decide.

### `deploy.yml`: "Deploy to GitHub Pages"

- **When:** on every push to `main`, which is what a merge is. It can also be started by hand from the *Actions* tab.
- **Build, in three steps:**
  1. It checks out the repository.
  2. It runs `python3 tools/build_manifest.py --stage _site`. That builds the list of photos again from the files, so nothing typed into `photos.json` by hand can show a photo. Then it copies the site into a new folder, `_site`, and leaves out `.git`, `.github`, system files and **the file of every photo that is not shown**. Its last line reads, for example, `Staged 26 file(s) in _site; left out 2 photo file(s) that are not shown.`
  3. It hands `_site`, and only `_site`, to GitHub Pages. Before this change it handed over the whole repository.
- **Deploy:** GitHub publishes that copy. The run's summary shows the address.

So a photo that waits has no address on the gallery's site. Its file is still in this public repository on github.com: no workflow can change that.

### The one setting: Pages must publish from GitHub Actions

<img src="../assets/icons/users-round.svg" width="16" height="16" alt=""> **For a person with the role, once.** Under *Settings › Pages › Build and deployment*, set **Source** to **GitHub Actions**.

Read on Dec 7, 2026, the source was still *Deploy from a branch* (`main`, the top folder). With that setting GitHub runs a second publish of its own on every push, named `pages-build-deployment`, and it publishes the whole branch, the files of waiting photos included. Whichever of the two finishes last is what visitors get. With **GitHub Actions** as the source, only `deploy.yml` publishes.

After the change, and after the next merge, check three things:

1. In the *Actions* tab there is one run for the push, "Deploy to GitHub Pages", and none named `pages-build-deployment`.
2. That run's build step ends with the `Staged ... left out ...` line.
3. <https://psychedelicsinrecovery.github.io/gallery/> loads, and <https://psychedelicsinrecovery.github.io/gallery/photos.json> lists only photos that show.

## <img src="../assets/icons/compass.svg" width="24" height="24" alt=""> When the builder speaks

| It says | It means | What to do |
|---|---|---|
| `waits: ...: no entry in _photos.json` | The photo has no words yet | Run `--draft`, then fill in the entry |
| `waits: ...: no recorded yes (consent)` | `consent` is empty, or holds a placeholder, or its date is not a real day | Record who confirmed it and the day, once the yes is in hand |
| `waits: ...: no alt text` | `alt` is empty | Say what the photo shows, in a sentence or two, naming no one |
| `waits: ...: it still carries its location (GPS); remove it and export again` | The file, or its thumbnail, says where it was taken | Export it again without location, and replace the file |
| `hidden: ...` | The entry says `"hidden": true` | Nothing, if that was meant |
| `... is not valid JSON ... Nothing was written.` | A comma or a quote mark is missing | Mend the file it names |
| `Check failed: ...` | At least one photo waits | Read the `waits:` lines above it |

## <img src="../assets/icons/users-round.svg" width="24" height="24" alt=""> Take a photo down

- **At once:** set `"hidden": true` on its entry in `_photos.json`, or take its `consent` back to `null`. Commit, open the pull request, and a person with the role merges it. In about a minute the photo is gone from the grid and the circle, and its file from the gallery's site.
- **From the repository too:** the file stays in this public repository and in its history until a person with the role decides how to remove it. That is their decision, not a helper's.

## <img src="../assets/icons/sprout.svg" width="24" height="24" alt=""> A gallery of your own on the same plan

What to carry over: `tools/build_manifest.py` with its tests, the two workflows, `assets/README.md`, and a page that reads `photos.json` and skips any photo without a recorded yes. Then set Pages to publish from GitHub Actions, and settle the questions at the end of `assets/README.md` before the first photo is committed: whose yes, who records it, and how a photo comes down.

<sub>Printable copy: [HOW-A-PHOTO-REACHES-THE-GALLERY.pdf](HOW-A-PHOTO-REACHES-THE-GALLERY.pdf). Print it again after a change: `sh tools/render-walkthrough.sh`.</sub>

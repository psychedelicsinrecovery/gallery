<!-- readme-standard: 2026-11-02 -->
<div align="center">

<img src="assets/banner.svg" width="100%" alt="The PIR Gallery: stars come out and join across a night sky, one sky holding many gatherings.">

# 🖼️ The PIR® Gallery

*The fellowship's own photo gallery, kept on GitHub.*

[![Live](https://img.shields.io/badge/Live-gallery-7c3aed?style=flat-square)](https://psychedelicsinrecovery.github.io/gallery/)
[![Licence](https://img.shields.io/badge/Licence-see_LICENSE-3b1f6e?style=flat-square)](./LICENSE)
![For](https://img.shields.io/badge/For-The_fellowship-64748b?style=flat-square)

<img src="assets/icons/map-pin.svg" width="16" height="16" alt=""> **You are here:** PIR® › `gallery` · public · `main` is the working branch

</div>

## <img src="assets/icons/compass.svg" width="24" height="24" alt=""> TL;DR

1. <img src="assets/icons/sprout.svg" width="16" height="16" alt=""> **What this is.** Every gathering's albums: the photos live in this repository and the gallery is a single HTML page.
2. <img src="assets/icons/users-round.svg" width="16" height="16" alt=""> **Who it is for.** Members with photos to add, trusted servants who place them, and anyone looking back at a gathering. Any photo comes down on request.
3. <img src="assets/icons/footprints.svg" width="16" height="16" alt=""> **Do this first.** [See the gallery](https://psychedelicsinrecovery.github.io/gallery/), or follow the [walkthrough](https://psychedelicsinrecovery.github.io/gallery/walkthrough.html) to add your photos.

> ### Hi — are you a member here looking to upload photos?
>
> You're in the right place, and it's easier than it looks. **[Let us walk you through the process →](https://psychedelicsinrecovery.github.io/gallery/walkthrough.html)**
>
> Two paths: upload to the shared Drive folder and a trusted servant places your photos with care —
> or follow the full walkthrough and see them live in about a minute.

The fellowship's own photo gallery for **Psychedelics In Recovery™ – PIR®** — every gathering's
albums, kept on GitHub. Live at: **https://psychedelicsinrecovery.github.io/gallery/**

A sibling of the [Convention site](https://github.com/psychedelicsinrecovery/convention-astro),
the [AstroLog](https://github.com/psychedelicsinrecovery/changelog-astro), and the
[Convention Hub](https://www.psychedelicsinrecovery.org/convention-hub/). One night sky,
many desks.

> 💡 **How this gallery began:** a WhatsApp request to connect Anne R.'s Pixieset album for the
> Inaugural Convention went wonderfully rogue — a shared Drive folder gathered the fellowship's
> photos from Denver, and the fellowship decided the photos of its recovery deserve a home it owns.
> The Pixieset album and Drive folder that sparked it are woven into the gallery itself.

## Why a gallery of our own

Pixieset is lovely for sharing right now — and this is the version the fellowship owns:

- **No platform.** The photos live in this repository; the gallery is a single HTML page.
- **No cost, no expiry.** GitHub Pages serves it free, fast, worldwide — until the day we outgrow GitHub (and what a day that will be).
- **Many albums, one home.** Not tied to one event: conventions, gatherings, service years — each album is a folder and a card.
- **Anonymity-aware.** Captions use first name + last initial, per the fellowship's tradition.
- **Consent first.** A photo shows only once its yes is recorded beside it, and any photo comes down on request to
  the gallery's trusted servants.
- **Two ways to look.** Every album is a grid, and you can also *sit in the circle*: the photos stand in a ring and
  one is lit at a time, with the lights up or down.

## The how-to guides (housed here)

This repo is home to the fellowship's friendly how-to guides:

- **[Add your photos to the gallery](https://psychedelicsinrecovery.github.io/gallery/walkthrough.html)** — the member-facing guide: Drive, browser-only, or full terminal path.
- **[Add a picture to the AstroLog](https://psychedelicsinrecovery.github.io/gallery/walkthrough-astrolog.html)** — the assets-shelf guide, moved here so every how-to lives under one roof.
- **[How a photo reaches the gallery](walkthroughs/HOW-A-PHOTO-REACHES-THE-GALLERY.md)** ([PDF](walkthroughs/HOW-A-PHOTO-REACHES-THE-GALLERY.pdf)): for trusted servants and helpers. The road from a recorded yes to the live page, what the two workflows do, and the one Pages setting that has to match.

## The photo workflow (for trusted servants and volunteers)

The full note for whoever receives the photos, with the sizes, the names, the words for each photo, the recorded
yes, taking a photo down, and what the trusted servants decide: **[`assets/README.md`](assets/README.md)**. The
member-facing version lives at the [walkthrough page](https://psychedelicsinrecovery.github.io/gallery/walkthrough.html).
The short version:

1. Photos arrive in the shared [Drive folder](https://drive.google.com/drive/folders/1zUL1fHkDIWJLKrtHzfFToceFoFl-PiTu?usp=sharing)
   (or any way they arrive — WhatsApp, email, a USB stick at a convention). This repository is public: a photo is
   seen the moment it is committed, so its yes comes first.
2. Make each one web-sized (long edge 2000 px), take its location out, and drop it into `assets/albums/<album-id>/`
   with a number prefix so the order is right: `01-opening-ceremony.jpg`, `02-...`.
3. Write its words and its recorded yes in `assets/albums/<album-id>/_photos.json` (`--draft` starts the entries):

   ```json
   { "01-opening-ceremony.jpg": { "title": "Opening ceremony", "credit": "Maria R.", "alt": "What the photo shows",
     "consent": { "confirmedBy": "<who confirmed it>", "on": "YYYY-MM-DD" } } }
   ```

4. Rebuild the manifest (no dependencies, just Python) and read what it says:

   ```sh
   python3 tools/build_manifest.py --draft   # first time for new photos: empty entries, never a yes
   python3 tools/build_manifest.py           # writes photos.json; lists every photo that waits, and why
   ```

   The manifest (`photos.json`) is what the gallery page reads. A photo without a recorded yes, without alt text,
   or still carrying its location waits, unseen. Album details go in `assets/albums/<album-id>/_meta.json`.
5. Commit and open a pull request into `main`. A person with the role merges; GitHub Actions builds the manifest
   again and publishes the gallery, without any photo that waits, in about a minute.

## Local preview and checks

```sh
python3 -m http.server 8000
# open http://localhost:8000

python3 tools/build_manifest.py --check   # "Check passed" means no photo waits
python3 -I tools/test_build_manifest.py   # the builder's own checks: a photo shows only with a recorded yes
```

## The structure

```
index.html         the gallery portal — album spot cards, origin story, masonry, the circle, lightbox
walkthrough.html   the member-facing photo walkthrough (linked from the opening blockquote)
walkthrough-astrolog.html  the AstroLog assets-shelf walkthrough (housed here for the suite)
walkthroughs/      how a photo reaches the gallery, as a page and a PDF (tools/render-walkthrough.sh prints it)
photos.json        the manifest the page reads (built by tools/build_manifest.py; the deploy builds it again)
assets/            the photographs, in album folders, each with _meta.json and _photos.json (assets/README.md)
tools/             build_manifest.py — scans assets/ and writes photos.json, holding back any photo without a
                   recorded yes; test_build_manifest.py — its checks
```

## Trademark

Psychedelics In Recovery™ – PIR®. The marks belong to the fellowship.

---

*Built with care for the fellowship by the PIR® Tech Committee's helpers.*

## <img src="assets/icons/git-pull-request.svg" width="24" height="24" alt=""> Suggest a change

Noticed something, or want a photo taken down? Tell the gallery's trusted servants: type `/techcom` in [PIR®'s Discord](https://discord.gg/MyprTq8w95). On GitHub, open an [issue](https://github.com/psychedelicsinrecovery/gallery/issues) or a pull request against `main`; a person with the role merges.

<sub>The front door follows the living [README standard](https://github.com/drasticstatic/my-template/blob/main/README-STANDARD.md). Copy it, improve it.</sub>

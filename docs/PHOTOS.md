# Choose photos for a new trip

Run the examples at the root of a checkout after `make setup`. The commands below read from the phone or a folder and write only to the Mac. There is no gallery server, cloud classifier or automatic Git upload. To work through an AI assistant, see [the project instructions](../AGENTS.md).

## 1. Pick a source

For the existing project, run the demo. The demo keeps the itinerary order and uses the saved aspect ratios, dates and places.

```sh
make demo
open .local/photos/demo/index.html
```

For a phone, connect one iPhone by USB, unlock it and accept the Mac’s trust prompt if needed. Keep the phone connected during indexing and import. Start with a limited scan.

```sh
.venv/bin/python work/photos.py scan --iphone --tags --limit 100
open .local/photos/phone/index.html
```

For a folder of originals exported from Photos, use a different library name.

```sh
.venv/bin/python work/photos.py --library summer scan --folder "$HOME/Pictures/Summer" --tags --limit 0
open .local/photos/summer/index.html
```

Each scan replaces that library’s index. Use separate library names to keep separate sets. The default name is `phone`. The scan visits DCIM folders and filenames in descending order. It reads available HEIC, HEIF, JPEG and PNG files to extract EXIF and make small previews. Video files, albums and iCloud-only originals outside DCIM are unavailable. The default cap is 100 unique matches. Use `--limit 0` to remove the cap. Full scans can take time because files are read over USB. Set `--after 2026-01-01 --before 2026-12-31` for an inclusive date range. The file timestamp is the fallback when capture time is unavailable.

The optional `--tags` flag uses Apple Vision on the Mac. Scene tags and location names are suggestions. The search checks for every query word in the date, name, ID, location or tags. Nearby known stops get their trip name. Other GPS coordinates use the bundled country boundaries. You can change any label or coordinates in the picker.

## 2. Find the best candidates

```sh
.venv/bin/python work/photos.py --library demo search "amsterdam bridge"
.venv/bin/python work/photos.py --library demo search --near 52.37,4.90 --radius-km 12
.venv/bin/python work/photos.py --library demo search
```

Each search prints JSON with short IDs, preview paths, dates, tags, coordinates and contact sheet paths. It refreshes that library’s index.html and sheet images. Only the sheets listed in the current result belong to that query. An empty query restores the full picker. The page also filters instantly without rerunning the command. Save a selection before refreshing the page.

## 3. Choose an order and save

Click photos in playback order. Use Up, Down or Remove to revise the sequence. Confirm each place name and latitude, longitude in decimal degrees. A missing location needs both fields before import. Press **Save selection** to download a small JSON file containing only IDs and locations. It contains private location data. If the browser chose a different filename, change the path in the command.

```sh
.venv/bin/python work/photos.py --library demo choose --file "$HOME/Downloads/travel-picks.json" --project holiday
.venv/bin/python work/remix.py holiday
open .local/projects/holiday/travel-map.mp4
```

For phone picks, omit `--library demo`. For a folder scan, repeat its library name. A project can contain 1–60 unique photos. The importer checks the phone and file hashes against the reviewed thumbnails. It writes only selected 1280×1280 GPU textures and project.json to a new local project. It never overwrites another selection. To revise a shortlist, save under a new project name.

For an alternative to clicking, pass IDs directly in the desired order. These two IDs come from the demo.

```sh
.venv/bin/python work/photos.py --library demo choose be7adf8e8f80 1590164a4ab1 --project canals
.venv/bin/python work/remix.py canals --hold 1.6
```

## 4. Refine the edit

The new-trip renderer reuses the 18 fps camera style, split title, stepped insets, cloud passes, day/night globe and 976×720 framing. It derives the year from the first photo, estimates solar time from longitude, and sets flight duration by distance. It uses a short closing orbit without the original cut’s hardcoded recap shots. Each card holds for about 1.1 seconds by default. Pass `--hold 1.6` to slow it down, or `--audio "/path/to/my-song.m4a"` to change the music. The track loops or trims to length and fades at the end. New edits use automatic timings. The original 40-second cut has its own hand-timed cues.

## Local data

Scans keep a source catalog and thumbnails in `.local/photos/<library>`. The picker operates offline. Old preview files may remain after a rescan. Selected projects are separate under `.local/projects/<project>`. To clear an index, remove only its local library folder. Editing a photo’s filename or re-exporting can defeat filename-based exclusions. Review contact sheets before choosing. Avoid committing personal indexes, raw photos and selection downloads.

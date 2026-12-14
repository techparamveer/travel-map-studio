# Travel Map Studio

Use [the photo CLI](docs/PHOTOS.md) and [the comparison guide](docs/LEARNING.md) when helping with a new trip.

1. Use the requested source. For a trusted USB iPhone, run `.venv/bin/python work/photos.py scan --iphone --tags --limit 100` with the requested date range. The default library is phone. Keep demo and folder libraries separate with `--library NAME` before the subcommand. Use a full scan for requests that explicitly cover the entire library. Report when a cap or inaccessible phone limits coverage.
2. Search with `work/photos.py search` and optional words, dates or GPS radius. Read the JSON and view the returned local sheets to compare compositions. Present a short numbered list with IDs, places and dates. Treat tags as suggestions. Preserve the exclusions in work/exclude.py, including in insets and recaps.
3. Use the user's ordered choices or saved selection JSON. Ask for missing choices or GPS when necessary. Import with `choose --project NAME` and render with `.venv/bin/python work/remix.py NAME`. Keep the original cut intact. Inspect the result with ffprobe and check sample frames, including a location change and the closing orbit.
4. Keep new catalogs, source paths, GPS data and renders local under .local. Share or commit new personal media only when the user requests it.

For the archived Avalon cut, use `make setup`, `make earth`, `make test` and `make render`. Use `make studies` to recreate the comparison checkouts. Historical scripts can reference removed images or overwrite older assets. Keep them for study.

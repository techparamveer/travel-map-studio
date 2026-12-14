# Travel Map Studio

Make a travel film from an ordered set of photos. A Metal globe moves between stops, the light follows the trip, and each landing opens into a short run of photo cards.

**[Download the original exports](https://github.com/techparamveer/travel-map-studio/releases/tag/v1.0.0)** · [Read all 49 prompts](docs/PROMPTS.md) · [Compare edits](docs/LEARNING.md) · [Choose new photos](docs/PHOTOS.md)

![Approved 30-photo cut](docs/storyboard.jpg)

## Rebuild the film

Use a Mac with Metal, the Apple Command Line Tools, the macOS supplemental Arial font, [uv](https://docs.astral.sh/uv/) and FFmpeg with libx264 and ffprobe. Rendering the portrait alternates also uses VideoToolbox. The original build used Python 3.13. Reserve several GB for maps, environments and output files.

```sh
gh repo clone techparamveer/travel-map-studio
cd travel-map-studio
make setup
make test
make earth
make render
```

Setup installs the pinned Python packages into a local environment and builds the Objective-C++ bridge. The Earth build works offline once dependencies are installed. It verifies all six rebuilt binary textures against [the saved SHA-256 checksums](docs/earth.sha256). No iPhone, Downloads folder or API key is needed for the original cut.

| Command | Result |
| --- | --- |
| `make render` | Two Avalon MP4s in the repository root at 1464×1080 and 976×720. Both have 720 frames, 18 fps, 40 seconds, 61:45 framing and stereo AAC. |
| `make portrait` | Two 1080×1920 So American alternatives, one full-screen and one on blue paper. |
| `make demo` | A local searchable gallery of the 30 retained photos with Apple Vision tags. Open `.local/photos/demo/index.html`. |
| `make studies` | Three side-by-side Git checkouts under `.local/trees`. See the [prompt guide](docs/LEARNING.md). |
| `make test` | Photo selection, exclusion, location, mock USB and source integrity tests. |

The render commands replace their named exports in the current checkout. Original encoded masters are preserved in the [private release](https://github.com/techparamveer/travel-map-studio/releases/tag/v1.0.0). Re-encoding can produce different bytes. Each custom selection gets its own local project.

## Start another trip

Try asking a coding assistant in this checkout to do the following.

> Search my connected iPhone for Amsterdam photos from August 2026. Prioritize bridges and canals. Show the strongest six with their IDs. Wait for my choices before importing. Keep my order and make a 61:45 preview with the same stepped reveal.

Use [the photo guide](docs/PHOTOS.md) to run the commands yourself. Personal library indexes, contact sheets, previews and new selections live under `.local`, which Git ignores. The photos already packaged in this private project remain available in every full clone.

## How the project fits together

| Part | Source |
| --- | --- |
| Earth | [Shader](work/globe.metal), [Metal bridge](work/gpu.mm), [map inputs](work/maps), [texture build](work/textures.py) and [cloud layer](work/cloud.py). The sphere is drawn procedurally in the shader. |
| Route and light | [Stops and solar position](work/timeline.py), [trip metadata](work/trips.json), [approved landing frames](docs/avalon-cues.tsv). |
| Motion and title | [Flight paths](work/journey40.py), [split title](work/split40.py), [stepped reveal](work/bounce18.py), [photo nesting](work/paper.py), [closing orbit](work/cinema.py). |
| Final picture and sound | [Avalon exporter](work/avalon.py), [sound files and analysis](work/audio), [first reference](work/reference.mp4), [second reference](work/newref.mp4), [measurements](work/reftiming). |
| New trips | [Phone and folder index](work/photos.py), [local classifier](tools/classify.swift), [picker](work/picker.html), [new-trip renderer](work/remix.py). |
| Photo sets | [30 approved render textures](work/original) and [28 earlier grades](work/graded). The square files store pixels for the GPU. The aspect manifest restores the intended crop. These are the working copies used for rendering. Camera originals remain on the phone. |

The original timing tables keep historical slot IDs so earlier cue numbers remain intelligible. [Exclusions](work/exclude.py) keep removed pictures and the removed stop out of the supported edits. Rejected images, screenshots showing them, the rest of the camera roll and superseded exports containing them are omitted. Earlier experimental scripts are preserved for reading. Some expect excluded material or overwrite old assets. Use the commands above for reproducible builds.

## Restore the exact masters and texture buffers

```sh
mkdir -p .local/release
gh release download v1.0.0 --dir .local/release --skip-existing
(cd .local/release && shasum -a 256 -c SHA256SUMS)
# Optional on a fresh checkout. Extracts the six original work/art/*.bin files.
tar -xf .local/release/Earth-Textures.tar.zst
shasum -a 256 -c docs/earth.sha256
```

The release contains both Avalon exports, both portrait exports, the supplied source clip, the Earth buffers and checksums. Keep the repository and release private. Satellite imagery is credited to NASA Earth Observatory and boundaries to Natural Earth. The soundtrack and reference clips belong to their respective creators.

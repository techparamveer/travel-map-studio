# Learning to direct a travel edit

Read [the original prompts](PROMPTS.md) in order. They preserve the false starts as well as the decisions that stuck. The examples below are new practice prompts. They are interpretations of the saved scripts and exports, not transcripts of the assistant’s replies.

## Compare the three stages

Run `make studies` from main. GitHub stores the branches. The command makes three independent checkouts in `.local/trees` and leaves existing checkouts alone. They share Git objects, so a change in one folder leaves the others available for comparison.

| Study | What survives | What to compare |
| --- | --- | --- |
| [01 · Early source](https://github.com/techparamveer/travel-map-studio/tree/studies/01-original) | All 29 files in the saved before-swarm source archive, plus the map kit. Source study only. | Look at the card framing and type in work/paper.py and the original timeline assumptions. Read [01–28](PROMPTS.md#01). |
| [02 · Stepped cards](https://github.com/techparamveer/travel-map-studio/tree/studies/02-bounce) | Reconstructed 18 fps cut after removing Macharen, with both So American layouts. | Compare the earlier timings in work/film.py with work/journey40.py, work/split40.py and work/bounce18.py. Read [29–44](PROMPTS.md#29). |
| [03 · Avalon](https://github.com/techparamveer/travel-map-studio/tree/studies/03-avalon) | Reconstructed final edit. The soundtrack is packaged with it. | [45](PROMPTS.md#45) keeps the image sequence and changes only the music and framing. Read work/avalon.py and compare [the actual cues](avalon-cues.tsv). |
| [Main](../README.md) | The working studio, phone search, selector, new-trip renderer and prompt archive. | [46–49](PROMPTS.md#46) turn a one-off edit into a repeatable workflow. |

There was no per-prompt Git history. These branches are checkpoints created during archiving. The original early scripts can reference deleted shots, old paths or outputs. For a runnable comparison, use the second and third folders or the [original exports](https://github.com/techparamveer/travel-map-studio/releases/tag/v1.0.0).

```sh
git diff studies/01-original studies/02-bounce -- work/paper.py work/globe.metal
git diff studies/02-bounce studies/03-avalon -- work/avalon.py Makefile
git diff studies/03-avalon main -- work/photos.py work/picker.html work/remix.py
```

## What changed the result

### 01–16 · Name the layers

The initial brief combined the globe, card movement, typography, photo count and music. The follow-ups clarified that the camera should move while the photos stay upright. In the final edit the sun changes with capture time, but the captions show just the location.

> Start over Dover. Fly the camera across a realistic day/night Earth. After landing, display two to five upright, borderless photos per stop. Keep the cards flat with no rotation, shadows or dotted route. Use lowercase location captions. Show me the first landing and one country change before rendering the rest.

### 17–27 · Describe texture and motion separately

[22](PROMPTS.md#22) asks for a paper feel. [23](PROMPTS.md#23) identifies flicker. A stable grain pattern and exposure blur are independent choices. Compare two adjacent frames over a quiet patch of ocean.

> Add fine grain fixed to the screen. Keep the camera nearly still while a photo is readable. Blur only during fast travel. Preserve the crop and show one full-size frame plus a three-second motion test.

When removing a shot, include its ID from the contact sheet and the scope. For example, ask to exclude the ID from the main sequence, all insets, and the closing recap, then request a replacement from the same stop. The source stays on the phone.

### 28–38 · Give the ending a duration

[30](PROMPTS.md#30) names two specific defects, an abrupt ending and a heavy text shadow. The saved code separates the camera, title drawing and audio fade. [31–38](PROMPTS.md#31) also distinguish a full song, a shorter excerpt and beat placement.

> Leave the last photo readable for one second. Spend the next four seconds pulling back through clouds to the Earth. Fade audio and picture together over the final half-second. Keep white lettering free of outlines and shadows. Show me only the last six seconds.

### 39–42 · Separate frame rate, pacing and bounce

The full track ran about 2 minutes 50 seconds. After the shorter social edit, [40](PROMPTS.md#40) set a 40-second target. At 18 fps that is 720 frames. Frame rate controls how movement is sampled. Hold lengths and flight times control how fast the trip feels. [42](PROMPTS.md#42) added a stepped scale change to the photos.

> Deliver 40 seconds at 18 fps. Keep the camera steady on each country. Give the opening title a centered hold, then split it around the first photo. Use the measured six-step reveal only when the picture changes. Reserve more flight time for crossing the Atlantic than for neighbouring countries. List the landing frames before encoding.

### 43–45 · Say what must survive a revision

The two short removal requests referred to an entire stop. The last music change preserved the 30 remaining photos and the existing timing. The final soundtrack was swapped without re-cutting the shots to new beats.

> Remove the entire Macharen stop, including its pictures and captions. Keep all other stops in order. For the Avalon version, lock all 30 landing frames, copy the supplied audio for 40 seconds, and crop the active map to 61:45. Check the top and bottom edges for blue strips.

## Try a controlled exercise

Start with [the 30-photo storyboard](storyboard.jpg). Save a six-photo sequence from the demo, including a pair from one place. Render it with `--hold 1.1`, keep a copy, then try `--hold 1.6`. Check whether captions become easier to read and whether the flight still feels natural. Vary only one setting per pass.

## A reusable brief

> Search my local library for [places and dates]. Show [count] candidate photos per stop with short IDs. Wait for my picks. Start over [place], then visit [ordered route]. Keep [specific features from a study]. Change only [one visual or timing decision]. Use [audio file and start time]. Deliver [duration, fps, aspect ratio]. Show the opening, one transition and the ending before exporting. Verify the shot IDs, duration, audio and frame edges.

# Dental video treatments · local archive

Retired from the local Gallery candidate on 2026-12-02. Neither maintained teaching collection uses the films; their remaining use is production reference. The experiment compared three 48-second films using the same narration and score. HyperFrames gave the strongest opening contrast, Remotion made the captioned format easy to reuse, and ManimGL made mineral loss and repair easiest to follow. The synchronized comparison and matched-time storyboard are useful for choosing a treatment for a future film. These findings concern the three authored cuts. Direct listening and clinical review were outside the recorded checks.

The local ZIP preserves the exact films, storyboard, soundtrack, captions, renderer sources, lockfiles, fonts and license, original findings, and replay instructions from `358521d5`. The ZIP is 25,223,189 bytes. Keep it for reuse. From the repository root on the machine holding the archive, restore into a new directory:

```sh
archive=.artifacts/recovery-cache/private/dental-video-treatments-358521d5.zip
printf '%s  %s\n' 1280ed007b6008f2816fab4d52649964f2a53b5e11b59c1f8df3cd232226c5d7 "$archive" | shasum -a 256 -c - &&
  restore=$(mktemp -d) && unzip -q "$archive" -d "$restore" &&
  python3 "$restore/experiments/dental-video-treatments/replay.py" check --payloads &&
  printf 'Restored to %s\n' "$restore"
```

Open `results/comparison.mp4` in the restored experiment for pacing, or the individual films for legibility. Fresh extraction verified all 41 files and fully decoded all four films.

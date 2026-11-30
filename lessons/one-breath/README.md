# One breath / 一次呼吸

A bounded local teaching prototype: **mechanics → airway route → gas exchange**.
The first two stages combine the existing s1233 lung morphs, reviewed V7
trachea and a [nasal-to-alveolar teaching route](airway-r01/README.md).
The third stage shows gas exchange in an original alveolar/capillary schematic.

## Open locally

Requires Git LFS, Python 3.11+ and a browser supporting WebGL2. Both lung models
and both reviewed V7 trachea variants use Git LFS. Restore the portable airway
route GLB from the [body-systems teaching backup](../../sites/body-systems-survey/README.md#restore-the-media)
before preparing the lesson. Preparation derives the smaller airway context
from that portable, keeping the reviewed V7 cutaway as a separate download.

```sh
git lfs install --local
git lfs pull --include="models/lung_*/exports/metadata-cleanup-r01/*.glb,models/trachea/exports/open-airway-r06/trachea-*.glb" --exclude=""
python3 lessons/one-breath/prepare.py
python3 lessons/one-breath/serve.py --port 8766
```

Open `http://127.0.0.1:8766`. The server binds only to loopback. Preparation resolves
every model from this script's repository, regardless of the working directory;
`--asset-root` optionally selects another hydrated checkout. It checks the input and
generated selection identities before staging the official Three.js 0.180.0 files
pinned in the [Gallery viewer lock](../../sites/anatomy-gallery/viewer.lock.json). Pass `--vendor-dir` with a previously
staged `vendor/` directory to reuse those bytes offline. A failed dependency read leaves
the destination free for retry. A new `.local/` output is required;
existing files are not overwritten. The model loader rejects missing, altered or
externally dependent assets. Asset failures show a retry action. A no-WebGL view
disables breath motion and labels any optional offline composition as static;
the authored exchange schematic remains available. Missing previews are disclosed.

In the ordinary Gallery, **One Breath** links the Body Systems respiratory route and
opens the same V7 cutaway in the 3D scene. **Airway Review → Trachea** opens the
corresponding open shell. Both selections share the [tracheal geometry recipe](../../models/trachea/exports/open-airway-r06/README.md).

## Learner controls

- **Mechanics:** take/pause one illustrative breath. Lung morphs, diaphragm/rib
  guides, airflow and labels share one breath state; the six-second playback is
  a pacing choice, not a physiological rate.
- **Airway** follows air from the nasal cavity through the pharynx and larynx
  to the trachea. Take the left main bronchus, left upper lobar bronchus and a
  compressed distal route to the terminal bronchiole and enlarged alveolar
  cluster. **Inspect the airway** switches between the whole path, upper
  airway, bronchial junction and terminal airways. **Open gas exchange**
  continues to the existing diagram. Stage and focus changes preserve progress.
- **Exchange:** select O₂ or CO₂. Air and blood remain visibly separated. Gas
  directions do not reverse during exhalation; exchange has its own continuing
  clock within the shared lesson state. **Pause visualization / Resume
  visualization** holds the schematic for reading, independently of the breath
  control, including when models or WebGL are unavailable. Pausing this
  illustration does not represent gas exchange stopping between breaths.

Reset returns to mechanics/rest while retaining language. EN/中文 covers labels,
actions, loading/error/preview states and short explanations. Reduced-motion
preference makes camera transitions immediate and starts the exchange illustration
as a still frame. The learner can explicitly resume it. Enabling reduced motion
during playback holds the current diagram; clearing the preference leaves it
paused until Resume or Reset. Reset retains language, availability and the motion
preference, and restores that preference's default illustration state. Port labels
use existing V7 terminal opening centers in the retained display frame. The guide route follows
inner-surface slice centers and is editorial, not computed flow.

## Interrupted 3D rendering

If the WebGL context is lost after startup, breath playback pauses at its current
progress and the 3D control becomes unavailable. A bilingual notice offers
**Reload lesson** to restart. Verified model status, language, stage and progress
are retained until that explicit reload; reload starts a fresh lesson. Native
context restoration does not resume playback. The independent exchange diagram,
gas selector and visualization Pause/Resume remain usable. Reset does not claim
to repair the renderer. This path uses the existing animation loop and does not
reload assets or attach extra listeners during model Retry.

The post-startup loss tests send event notifications to the actual app with DOM
and renderer doubles. They are handler evidence, not forced live WebGL loss,
actual browser recovery or blank-canvas observations.

## Evidence boundaries

The [airway review](../../reviews/one-breath/airway-r01/README.md) includes a
local Chrome WebGL journey, matched clean GLB views and the two-phase lung
check. It covers playback, all four airway views, the gas-exchange link and a
390 px Chinese reset view. The earlier [availability revision](review/availability-status.md)
covers separate model/error cases. Post-startup context loss still has
event-harness coverage. The protected CI-only Firefox probes are separate.

The offline images are actual Blender renders of geometry/morph snapshots emitted
by the same Three.js loader and scene/state functions used by the app. The
bilingual storyboard is an offline composition, not a screenshot of this HTML UI.
The exchange SVG uses the same function as the app. Independent review resolved
out-of-lumen markers, pause drift, midpoint naming and fallback-state defects.
See [review receipts](review/README.md).

```sh
node --test lessons/one-breath/tests/state.test.mjs lessons/one-breath/tests/consumer.test.mjs lessons/one-breath/tests/ui.test.mjs
python3 tools/verify.py offline
```

The 37 targeted Node checks exercise shared state, reset/stage/language data,
actual pinned GLTFLoader/morph consumption, ports, pause behavior and missing/
corrupt-asset rejection/retry. The UI event tests run the actual app body with
DOM, loader and renderer doubles, including detached preview callbacks, independent
exchange pause/resume and reduced-motion defaults/changes. They check that a held
schematic remains byte-stable and is not replaced on every animation frame. They do
not click browser controls, decode preview images or prove layout or WebGL.
The initial source checkpoint's repository offline gate separately passed 183
tests and metadata/pointer checks. See the [repository setup receipt](review/repository-setup.json)
for the fresh checkout's preparation, exact asset/vendor identities and scoped checks.

Optional offline evidence, using Blender 4.3.2 and Inkscape:

```sh
node lessons/one-breath/tests/capture.mjs /tmp/one-breath-NEW
blender --background --factory-startup --python-exit-code 1 \
  --python lessons/one-breath/tests/render_offline.py -- --input /tmp/one-breath-NEW
node lessons/one-breath/tests/board.mjs /tmp/one-breath-NEW
```

For optional static fallback images, copy the resulting `mechanics-rest.png`,
`mechanics-in.png` and `airway.png` into `.local/previews/`. These are labelled
static in the app. No rerender is needed when retained matching evidence exists.

## Sources and limitations

[Attribution and licenses](licenses/ATTRIBUTION.md) and [exact asset identities](assets.json)
travel with the prototype. Source-derived display surfaces are not a healthy atlas.
The retained lung morphs and the diaphragm/rib guides are illustrative. Tracheal
thickness, interior and cuts are authored, not measured specimen wall. Neutral
teaching materials replace source texture display in memory; source GLBs are intact.
No quantitative physiology, biomechanics, CFD, histology or clinical validation.

[OpenStax 22.3](https://openstax.org/books/anatomy-and-physiology-2e/pages/22-3-the-process-of-breathing)
supports diaphragm/chest expansion drawing air in and passive recoil during quiet
expiration. [OpenStax 22.4](https://openstax.org/books/anatomy-and-physiology-2e/pages/22-4-gas-exchange)
supports opposite O₂/CO₂ movement across the alveolar–capillary barrier. The
schematic omits tissue layers and measurements; no reference artwork was copied.
The Techartist page was architectural prompt guidance only; its web page could
not be opened through the available browsing tool. No code or media from it was used.

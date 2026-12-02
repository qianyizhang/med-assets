"""Install the opt-in Worked echo renderer and its frozen acquisition poses."""

import json
import subprocess
from functools import cache

from assetkit.ultrasound.runtime import RUNTIME_PACKAGE, runtime_file
from med_assets.artifacts import repo_file

from .overlay import PACKAGE, REPO, STUDY, encoded, replace_once

TAG = "wave5e-"
RUNTIME = TAG + "echo-runtime.js"
CASES = {"echo-normal", "echo-aortic-stenosis", "echo-limited"}
CHEST = {"skin", "bones", "cartilage"}

MODULES = {
    RUNTIME: f"{RUNTIME_PACKAGE}/worked_slicer/worked-echo.js",
    "wave5e-chamber-motion.mjs": "models/cardiac_echo_chambers/motion.mjs",
    "wave5e-valve-geometry.mjs": "models/cardiac_echo_valves/valve-geometry.mjs",
    "wave5e-as-clock.mjs": "models/cardiac_echo_valves/as-clock.mjs",
    "wave5e-flow-corridor.mjs": "models/cardiac_echo_valves/flow-corridor.mjs",
    "wave5e-echo-phase.js": f"{RUNTIME_PACKAGE}/worked_slicer/echo-phase.js",
    "wave5e-echo-flow.js": f"{RUNTIME_PACKAGE}/worked_slicer/echo-flow.js",
}


@cache
def frozen_poses():
    source = """
import {readFileSync} from 'node:fs';
import {chapters, sample} from './cases/echo/playable.js';
const records = JSON.parse(readFileSync('./cases/echo/cases.json'));
const cases = Object.fromEntries(records.map(record => [record.id,
  Object.fromEntries(chapters(record).map(chapter => [
    chapter.id, {
      frame: chapter.evidenceFrame,
      view: chapter.view,
      mode: chapter.mode,
      signal: chapter.signal,
      poses: Array.from({length: chapter.frames}, (_, frame) => {
        const {plane} = sample(chapter, frame, record);
        const {origin, right, down, depth, halfAngle} = plane;
        return {origin, right, down, depth, halfAngle};
      }),
    },
  ])),
]));
process.stdout.write(JSON.stringify(cases));
"""
    command = subprocess.run(
        ["node", "--input-type=module", "-e", source], cwd=STUDY, check=True, capture_output=True
    )
    return json.loads(command.stdout)


def check_visit(record):
    visit = record["id"]
    config = record["workedSlicer"]
    parts = {part["id"]: part for part in config["parts"]}
    if not parts.keys() >= CHEST or any(not parts[key]["displayOnly"] for key in CHEST):
        raise ValueError(f"Worked echo requires all three governed chest meshes: {visit}")
    if config["runtimeSource"] != "registered-echo":
        raise ValueError(f"Expected the governed echo runtime: {visit}")
    requires = config.get("reportRequires")
    chapters = {chapter["id"]: chapter for chapter in config["chapters"]}
    if (
        not requires
        or not requires["chapters"]
        or not requires["unavailable"]
        or not set(requires["chapters"]) <= chapters.keys()
    ):
        raise ValueError(
            f"The Worked echo impression must depend on active acquired chapters: {visit}"
        )
    for key, chapter in chapters.items():
        original = frozen_poses()[visit][key]
        echo = chapter["echo"]
        pose = chapter["pose"]
        saved = original["poses"][original["frame"]]
        if (
            chapter["acquisition"] != "runtime-slicer"
            or chapter["frames"] != len(original["poses"])
            or chapter["evidenceFrame"] != original["frame"]
            or any(echo[field] != original[field] for field in ("view", "mode", "signal"))
            or any(
                abs(a - b) > 1e-6
                for field, source in (("contact", "origin"), ("width", "right"), ("beam", "down"))
                for a, b in zip(pose[field], saved[source], strict=True)
            )
            or abs(pose["fieldDepthMm"] - saved["depth"]) > 1e-6
            or not chapter["requiredParts"]
        ):
            raise ValueError(
                f"Acquisition differs from its frozen named pose or saved frame: {visit}/{key}"
            )


def _frame_module():
    source = runtime_file(REPO, "worked_slicer/echo-heart-frame.js").read_text()
    imports, source = source.split("const CHAMBERS", maxsplit=1)
    imports = imports[: imports.index("export {")]
    for previous, target in {
        "./heart-geometry-source.js": "../../cardiac/heart-geometry.js",
        "./heart-slice.js": "../../cardiac/heart-slice.js",
        "./registered/chamber-motion.mjs": "./wave5e-chamber-motion.mjs",
        "./registered/valve-geometry.mjs": "./wave5e-valve-geometry.mjs",
        "./registered/echo-phase.js": "./wave5e-echo-phase.js",
        "./registered/mesh-slicer.js": "../../mesh-slicer.js",
    }.items():
        imports = replace_once(imports, previous, target)
    imports = replace_once(imports, "import {probePlane} from './heart-poses.js';\n", "")
    imports = replace_once(
        imports, "heartSection as sliceSheets, largestContour", "heartSection as sliceSheets"
    )
    source = "const CHAMBERS" + source.split("export function measurementContour", maxsplit=1)[0]
    source = source.replace("export function ", "function ")
    begin, end = source.index("const VIEW_TARGETS"), source.index("const pairIds")
    source = source[:begin] + source[end:]
    begin, end = source.index("const allParts"), source.index("const rest")
    source = source[:begin] + source[end:]
    begin, end = source.index("let bindingTable;"), source.index("function evaluate")
    source = (
        source[:begin]
        + """let revision = 0;
const variant = record.id === 'echo-normal' ? 'normal' : 'aortic-stenosis';
const config = record.workedSlicer;
const bindingTable = Object.fromEntries(config.parts.filter(part => !part.displayOnly).map(part => [
  part.id, {...part, referencePhase: part.ref.export.startsWith('as-') ? .20 : 0},
]));
"""
        + source[end:]
    )
    source = replace_once(
        source,
        "const parts = registeredEchoParts(frame, options);\n  for (const [id, mesh] of Object.entries(evaluateValves(frame))) parts.set(id, mesh);",
        """const parts = registeredEchoParts(frame, {
    ...options, ...(variant === 'aortic-stenosis' && !options?.nativeReference ? {lvotDiameterMm: 21} : {}),
  });
  for (const [id, mesh] of Object.entries(evaluateValves(frame, {variant}))) {
    parts.set(id.replace(/^as-aortic-/, 'aortic-'), mesh);
  }""",
    )
    source = replace_once(
        source,
        "evaluate(sourceFrame(phase))",
        "evaluate(sourceFrame(phase), {nativeReference: true})",
    )
    begin, end = (
        source.index("async function loadTable"),
        source.index("async function acquireGeometry"),
    )
    source = source[:begin] + source[end:]
    source = replace_once(
        source, r"!/^meshes\/[a-z0-9-]+\.mesh$/.test(entry.file)", "!entry.file.endsWith('.mesh')"
    )
    source = replace_once(
        source, "entry.referencePhase !== 0", "![0, .20].includes(entry.referencePhase)"
    )
    source = replace_once(
        source,
        "new URL('./registered/' + entry.file, import.meta.url)",
        "new URL(entry.file, new URL(config.mediaRoot, import.meta.url))",
    )
    begin, end = source.index("async function loadGeometry"), source.index("function point")
    source = (
        source[:begin]
        + """async function loadGeometry() {
  await Promise.all(Object.keys(bindingTable).map(id => loadPart(id, bindingTable, false)));
  return [...failed];
}

"""
        + source[end:]
    )
    source = replace_once(
        source,
        "return {chambers, muscleCuts, valveCuts, geometryRevision: frame.geometryRevision};",
        """const calcificCuts = ['as-calcific-a', 'as-calcific-b', 'as-calcific-c']
    .flatMap(id => frame.parts.has(id) ? cut(frame.parts.get(id)) : []);
  return {chambers, muscleCuts, valveCuts, calcificCuts, geometryRevision: frame.geometryRevision};""",
    )
    implementation = "\n".join(("  " + line if line else "") for line in source.splitlines())
    return (
        imports
        + "export function createRegisteredEchoFrame(record) {\n"
        + implementation
        + "\n  return {loadGeometry, heartFrame, heartSection};\n}\n"
    ).encode()


def modules():
    chest = (PACKAGE / "standalone_echo/chest-visibility.js").read_text()
    chest = replace_once(chest, "./torso/registration.js", "../../cardiac/torso/registration.js")
    renderer = (STUDY / "cardiac/heart-echo.js").read_text()
    for source in ("heart-slice.js", "heart-poses.js"):
        renderer = replace_once(renderer, "./" + source, "../../cardiac/" + source)
    renderer = replace_once(
        renderer,
        "for (const name of STRUCTURES[plane.id] ?? []) {",
        "for (const name of (plane.structures ?? STRUCTURES[plane.id] ?? [])) {",
    )
    renderer = replace_once(
        renderer,
        "const lumen = slice.chambers[name].lumen;",
        "const lumen = slice.chambers[name]?.lumen ?? [];",
    )
    return {
        **{name: repo_file(REPO, path).read_bytes() for name, path in MODULES.items()},
        "wave5e-echo-frame.js": _frame_module(),
        "wave5e-chest-visibility.js": chest.encode(),
        "wave5e-heart-echo.js": renderer.encode(),
    }


def pose_module(visit, config):
    selected = {chapter["id"] for chapter in config["chapters"]}
    poses = {key: item["poses"] for key, item in frozen_poses()[visit].items() if key in selected}
    return encoded(poses)

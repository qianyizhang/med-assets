"""Reuse the reviewed bilateral duplex frame for Worked carotid chapter authoring."""

from assetkit.recipe_inputs import load_recipe_asset

import json
import struct
import subprocess
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import numpy as np
from branch_geometry import separate_daughters
from build_study import unit
from build_survey import closed_tube, load_line, load_mesh
from fit_abdomen import outer_contact_offsets
from geometry import VOXEL_MM
from med_assets.artifacts import verify_bytes
from verify_mesh_slicer import contour_error, endpoint_error, loop_segments, sampled_segments
from worked_slicer.compact import encoded

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[2]
REPO = STUDY.parents[1]
SURVEY = STUDY / "carotid-survey"
STAGE = (
    REPO / ".artifacts/wave-5c-bundles/batch-2/candidate/ultrasound-player/wave5c/carotid-survey"
)
BINDINGS = STAGE.parents[2] / "verification/duplex-bindings.json"
ATLAS = REPO / ".artifacts/ultrasound-wave5-gallbladder-torso/production/duplex-source/atlas"
GEOMETRY_DIGEST = "fe231eee4e1e78c5da8fda063346fd2adf3b7e19601694cf3c5087ce091604f8"
BINDINGS_DIGEST = "291a81a4df59588496405794d26a8e6f9d94713ac5b018c044b09517140f3c33"
ATLAS_MANIFEST_DIGEST = "45d90f6b75563607c41a7eb78c750e8f15d86f559c32a23b0f5cc62ec68a1a25"
MANIFEST = "18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0"
WORKED = "1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1"
FRAMES, SAVED, LIMIT = 29, 14, 0.5
SIDES = ("right", "left")
VESSELS = {
    "cca": ("common carotid artery", "CCA", "#b95452"),
    "ica": ("internal carotid artery", "ICA", "#dc785e"),
    "eca": ("external carotid artery", "ECA", "#c99352"),
    "vertebral": ("vertebral artery", "vertebral artery", "#bd605d"),
    "subclavian": ("subclavian artery", "subclavian artery", "#ad565d"),
}
DUPLEX = {
    "proximal-cca": ("cca-prox", "Proximal CCA"),
    "distal-cca": ("cca-dist", "Distal CCA"),
    "proximal-ica": ("ica-prox", "Proximal ICA"),
    "distal-ica": ("ica-dist", "Distal ICA"),
    "eca": ("eca", "ECA"),
    "vertebral": ("vertebral", "Vertebral"),
}
NORMAL_VELOCITIES = {
    "right": [(87, 17, 55), (72, 16, 58), (84, 26, 55), (79, 28, 58), (94, 9, 56), (44, 13, 54)],
    "left": [(91, 19, 54), (76, 17, 56), (92, 29, 58), (86, 27, 57), (103, 10, 56), (49, 14, 53)],
}
NORMAL_CHAPTER_IDS = tuple(
    f"{side}-{key}"
    for side in SIDES
    for key in ("transverse", "cca-gray", "bifurcation-gray", "ica-gray", "color", *DUPLEX)
)


def identity(raw):
    return {"sha256": sha256(raw).hexdigest(), "bytes": len(raw)}


def pinned_json(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Unexpected source digest: {path}")
    return json.loads(raw)


def decode_mesh(path):
    raw = path.read_bytes()
    vertices, faces = struct.unpack_from("<II", raw)
    if len(raw) != 8 + 12 * (vertices + faces):
        raise ValueError(f"Incomplete packed mesh: {path}")
    return (
        np.frombuffer(raw, "<f4", 3 * vertices, 8).reshape(-1, 3).astype(float),
        np.frombuffer(raw, "<u4", 3 * faces, 8 + 12 * vertices).reshape(-1, 3),
    )


def station_pose(view):
    return {
        **{key: view[key] for key in ("contact", "width", "beam")},
        "fieldWidthMm": view["faceWidthMm"],
        "fieldDepthMm": (view["heightPx"] - view["centerPx"][1] - 1) * view["mmPerPx"],
    }


def section_segments(mesh, pose):
    """Intersect raw reference triangles independently of the runtime slicer."""
    vertices, faces = mesh
    width, beam = (np.asarray(pose[key]) for key in ("width", "beam"))
    local = vertices - pose["contact"]
    half = np.einsum("ij,j->i", local, np.cross(width, beam))
    triangles, distances = local[faces], half[faces]
    mixed = (distances.min(axis=1) <= 0) & (distances.max(axis=1) > 0)
    triangles, distances = triangles[mixed], distances[mixed]
    next_distances = np.roll(distances, -1, axis=1)
    crosses = (distances > 0) != (next_distances > 0)
    start, end = triangles[crosses], np.roll(triangles, -1, axis=1)[crosses]
    first, second = distances[crosses], next_distances[crosses]
    points = start + (end - start) * (first / (first - second))[:, None]
    projected = (np.einsum("ij,j->i", points, axis) for axis in (width, beam))
    return np.column_stack(tuple(projected)).reshape(-1, 2, 2)


def chord(segments, axis, at, inside=None):
    """Get the independent chord through a known interior point, or the longest chord."""
    across = int(axis == "width")
    a, b = segments.transpose(1, 0, 2)
    crossing = ((a[:, across] <= at) & (at < b[:, across])) | (
        (b[:, across] <= at) & (at < a[:, across])
    )
    a, b = a[crossing], b[crossing]
    depths = np.sort(
        a[:, 1 - across]
        + (b[:, 1 - across] - a[:, 1 - across])
        * (at - a[:, across])
        / (b[:, across] - a[:, across])
    )
    spans = list(zip(depths[::2], depths[1::2], strict=True))
    if inside is None:
        lo, hi = max(spans, key=lambda limits: limits[1] - limits[0])
    else:
        ((lo, hi),) = ((a, b) for a, b in spans if a < inside < b)
    return [[at, float(v)] if across == 0 else [float(v), at] for v in (lo, hi)]


def waveform(psv, edv):
    return [[0, edv], [0.175, psv], [0.27, 0.62 * psv], [0.62, 0.38 * psv], [1, edv]]


class CarotidSources:
    """Load exact registered ports and independent, source-traced triangle references."""

    def __init__(self, survey=STAGE, bindings=BINDINGS, atlas=ATLAS):
        self.stage = pinned_json(survey / "data/protocol-geometry.json", GEOMETRY_DIGEST)
        self.stations = {row["id"]: row for row in self.stage["stations"]}
        stage_bindings = pinned_json(bindings, BINDINGS_DIGEST)
        manifest = pinned_json(SURVEY / "source-manifest.json", ATLAS_MANIFEST_DIGEST)
        self.paths = {}
        self.references = {}
        self.parts = {}
        self.atlas_digests = {}

        def add(part_id, route, reference, label, color, tissue, opacity):
            binding = stage_bindings[f"/ultrasound-player/wave5c/carotid-survey/{route}"]
            export = self.lookup_export(binding["ref"])
            path = REPO / export["path"]
            raw = verify_bytes(path.read_bytes(), export)
            verify_bytes((survey / route).read_bytes(), {"path": route, **binding})
            if identity(raw) != {key: binding[key] for key in ("sha256", "bytes")}:
                raise ValueError(f"5C-2 binding no longer identifies {part_id}")
            part = {
                "id": part_id,
                "label": label,
                "ref": binding["ref"],
                "file": f"{part_id}.mesh",
                **identity(raw),
                "displayOnly": tissue is None,
                "tissue": tissue,
                "color": color,
                "opacity": opacity,
            }
            if tissue is not None:
                part["tint"] = list(bytes.fromhex(color.removeprefix("#")))
            self.register(part, path, reference)

        def native_raw(part_id):
            name = f"{part_id}.npz"
            raw = (atlas / name).read_bytes()
            if sha256(raw).hexdigest() != manifest["files"][name]:
                raise ValueError(f"Unexpected native atlas member: {name}")
            self.atlas_digests[name] = identity(raw)
            return raw

        for side in SIDES:
            meshes = {}
            lines = {}
            for vessel in VESSELS:
                part_id = f"{side}-{vessel}"
                raw = native_raw(part_id)
                meshes[vessel] = closed_tube(load_mesh(BytesIO(raw)))
                lines[vessel] = load_line(BytesIO(raw), vessel, side)
            separate_daughters(meshes, lines)
            for vessel, (name, _, tint) in VESSELS.items():
                part_id = f"{side}-{vessel}"
                add(
                    part_id,
                    f"data/scenes/{part_id}.mesh",
                    meshes[vessel],
                    f"{side.title()} {name}",
                    tint,
                    "lumen",
                    0.82,
                )
            jugular = f"{side}-jugular"
            add(
                jugular,
                f"data/scenes/{jugular}.mesh",
                load_mesh(BytesIO(native_raw(jugular))),
                f"{side.title()} internal jugular vein",
                "#769aca",
                None,
                0.58,
            )

        native_skin = load_mesh(BytesIO(native_raw("skin")))
        add(
            "skin-contact",
            "data/scenes/skin.mesh",
            native_skin,
            "Sealed atlas skin",
            "#d1a88d",
            None,
            0.26,
        )
        add("skin-display", "skin-display.mesh", None, "Neck skin", "#d1a88d", None, 0.26)
        self.parts["skin-display"]["skin"] = True
        self.display_skin = decode_mesh(self.paths["skin-display"])

    @staticmethod
    def lookup_export(ref):
        record = load_recipe_asset(REPO / ref['record'])
        if ref["asset"] != record["assetId"]:
            raise ValueError(f"Unexpected AssetKit identity: {ref['record']}")
        (revision,) = (row for row in record["revisions"] if row["revisionId"] == ref["revision"])
        (port,) = (row for row in revision["exports"] if row["id"] == ref["export"])
        return port

    def register(self, part, path, reference):
        """Register an explicit variant with an independently authored reference mesh."""
        verify_bytes(path.read_bytes(), {"path": str(path), **part})
        key = part["id"]
        self.parts[key], self.paths[key], self.references[key] = part, path, reference

    def part(self, key):
        """Return a copy of a registered part declaration."""
        return dict(self.parts[key])

    def parts_for(self, chapters):
        keys = dict.fromkeys(part for chapter in chapters for part in chapter["parts"])
        return [self.part(key) for key in keys]

    def pose(self, station, view):
        """Return a 5C-2 transverse/longitudinal pose or its registered steered sampling plane."""
        row = self.stations[station]
        if view not in ("doppler", "color"):
            return station_pose(row["views"][view])
        gate = row.get("colorGate", row["gate"]) if view == "color" else row["gate"]
        longitudinal = station_pose(row["views"]["longitudinal"])
        normal = np.cross(longitudinal["width"], longitudinal["beam"])
        beam = np.asarray(gate["beamDirection"])
        width = unit(np.cross(beam, normal))
        center = np.asarray(gate["center"])
        contact = self.seat(center, beam)
        # Retain at least 13 mm behind the target at the steered contact.
        depth = max(longitudinal["fieldDepthMm"], float((center - contact) @ beam + 13))
        return {
            **longitudinal,
            "contact": contact.tolist(),
            "width": width.tolist(),
            "beam": beam.tolist(),
            "fieldDepthMm": depth,
        }

    def seat(self, center, beam):
        skin = self.references["skin-contact"]
        origin = center - 200 * beam
        (distance,) = outer_contact_offsets(
            skin[0] / VOXEL_MM, skin[1], [origin / VOXEL_MM], [beam]
        )
        return origin + distance * beam

    def context(self, side, pose):
        """Keep open native jugular context as a separate model when the plane intersects it."""
        jugular = f"{side}-jugular"
        points = sampled_segments(section_segments(self.references[jugular], pose), pose)
        return [jugular, "skin-display"] if len(points) else ["skin-display"]

    def doppler(self, station, velocities, *, color_only=False, lumen=None):
        row = self.stations[station]
        gate = row.get("colorGate", row["gate"]) if color_only else row["gate"]
        center, axis = np.asarray(gate["center"]), np.asarray(gate["flowDirection"])
        side = row["side"]
        segment = row["segment"]
        flow_part = "cca" if segment == "bulb" else segment.split("-")[0]
        return {
            "lumen": lumen or f"{side}-{flow_part}",
            "gateVoxel": center.tolist(),
            "centerlineVoxel": [(center - axis).tolist(), (center + axis).tolist()],
            "prfHz": 18000,
            "frequencyMHz": 5,
            "lengthMm": min(2, gate["diameterMm"] / 2),
            "colorOnly": color_only,
            "colorHalfSizeMm": [10, 7],
            "station": {
                "side": side,
                "segment": segment,
                "waveform": waveform(*velocities),
                "physiologicalDirection": "cranial",
            },
        }

    def normal_chapter(self, canonical_id, *, visit="carotid-normal", velocities=None):
        """Return the Worked chapter and its independent station metadata for a normal-side ID."""
        side, key = canonical_id.split("-", 1)
        prefix = f"{visit}-{side}"
        if key in DUPLEX:
            station, title = DUPLEX[key]
            station = f"{side}-{station}"
            legacy = NORMAL_VELOCITIES[side][list(DUPLEX).index(key)]
            velocity = velocities or legacy[:2]
            pose = self.pose(station, "doppler")
            doppler = self.doppler(station, velocity)
            required = [doppler["lumen"]]
            chapter = self.chapter(
                canonical_id,
                f"{side.title()} · {title} · PW Doppler",
                f"{prefix}-spectra.svg",
                pose,
                required,
                f"The centered gate samples the {side} {title}. "
                "Read the modeled angle, PSV and EDV at the saved frame.",
            )
            chapter["doppler"] = doppler
            return chapter, {
                "station": station,
                "view": "doppler",
                "legacyPSVEDVAngle": list(legacy),
            }

        station, view, name, observation = {
            "transverse": (
                "bulb",
                "transverse",
                "transverse CCA to ICA and ECA",
                "Follow the CCA into the fork. The saved plane shows the two daughter lumens.",
            ),
            "cca-gray": (
                "cca-dist",
                "longitudinal",
                "CCA long-axis grayscale",
                "Follow the common carotid lumen in long axis.",
            ),
            "bifurcation-gray": (
                "bulb",
                "longitudinal",
                "bifurcation long-axis grayscale",
                "Follow the common trunk to the two separately modeled daughter branches.",
            ),
            "ica-gray": (
                "ica-prox",
                "longitudinal",
                "ICA long-axis grayscale",
                "Follow the proximal ICA lumen in its own long-axis plane.",
            ),
            "color": (
                "bulb",
                "color",
                "long-axis color Doppler",
                "Inspect signed color in the visible bulb lumen at the saved acquisition.",
            ),
        }[key]
        station = f"{side}-{station}"
        pose = self.pose(station, view)
        required = {
            "transverse": [f"{side}-ica", f"{side}-eca"],
            "longitudinal": [f"{side}-cca", f"{side}-ica", f"{side}-eca"]
            if key == "bifurcation-gray"
            else [f"{side}-{'cca' if key == 'cca-gray' else 'ica'}"],
            "color": [f"{side}-cca"],
        }[view]
        image = "short" if view == "transverse" else "color" if view == "color" else "gray"
        chapter = self.chapter(
            canonical_id,
            f"{side.title()} · {name}",
            f"{prefix}-{image}.svg",
            pose,
            required,
            observation,
        )
        if view == "color":
            chapter["doppler"] = self.doppler(
                station, NORMAL_VELOCITIES[side][1][:2], color_only=True
            )
        if key == "transverse":
            self.transverse_timeline(chapter, side)
        return chapter, {"station": station, "view": view}

    def chapter(self, key, title, image, pose, required, observation):
        side = key.split("-", 1)[0]
        return {
            "id": key,
            "title": title,
            "viewImage": image,
            "observation": observation,
            "acquisition": "runtime-slicer",
            "frames": FRAMES,
            "evidenceFrame": SAVED,
            "stepMm": 0,
            "parts": [*required, *self.context(side, pose)],
            "requiredParts": required,
            "marks": [],
            "exceptions": [],
            "pose": pose,
        }

    def transverse_timeline(self, chapter, side):
        rows = self.stage["tracking"][side]
        key = min(
            range(len(rows)),
            key=lambda i: abs(rows[i]["contact"][2] - chapter["pose"]["contact"][2]),
        )
        samples = (
            np.r_[
                np.linspace(key - 16, key, SAVED + 1),
                np.linspace(key, key + 15, FRAMES - SAVED)[1:],
            ]
            .round()
            .astype(int)
        )
        poses = [station_pose(rows[i]) for i in samples]
        poses[SAVED] = chapter["pose"]
        fields = ("contact", "width", "beam", "fieldDepthMm")
        chapter["poseTimeline"] = {
            "fields": list(fields),
            "rows": [[p[k] for k in fields] for p in poses],
        }
        chapter["parts"] = list(dict.fromkeys([f"{side}-cca", *chapter["parts"]]))

    def verify(self, chapters, chapter_references, output):
        """Compare runtime contours, calipers and saved gates to raw/replayed source cuts."""
        output.mkdir(parents=True, exist_ok=True)
        input_rows = []
        use_parts = set()
        for row in chapters:
            parts = [key for key in row["parts"] if not self.parts[key]["displayOnly"]]
            use_parts.update(parts)
            input_rows.append(
                {"id": row["id"], "pose": row["pose"], "marks": row["marks"], "parts": parts}
            )
        request = {
            "mmPerUnit": 1,
            "chapters": input_rows,
            "meshes": [
                {
                    "id": key,
                    "path": str(self.paths[key]),
                    "sha256": self.parts[key]["sha256"],
                    **(
                        {"meshToVoxel": self.parts[key]["meshToVoxel"]}
                        if "meshToVoxel" in self.parts[key]
                        else {}
                    ),
                }
                for key in sorted(use_parts)
            ],
        }
        request_path = output / "runtime-cuts-request.json"
        request_path.write_bytes(encoded(request))
        cuts = json.loads(
            subprocess.check_output(
                ["node", str(STUDY / "mesh-slicer-cuts.mjs"), str(request_path)], cwd=REPO
            )
        )
        reference_calipers = {}
        results = {}
        for chapter, request_chapter in zip(chapters, input_rows, strict=True):
            key = chapter["id"]
            pose = chapter["pose"]
            parts = request_chapter["parts"]
            actual = cuts[key]
            segments = {part: section_segments(self.references[part], pose) for part in parts}
            contours = {
                part: contour_error(
                    sampled_segments(segments[part], pose),
                    sampled_segments(
                        loop_segments(actual["sections"][part].get("loops", [])), pose
                    ),
                    LIMIT,
                )
                for part in parts
            }
            for part in chapter["requiredParts"]:
                contours[part]["pass"] = bool(
                    contours[part]["pass"] and contours[part]["referenceSamples"]
                )
            measures = {}
            reference_calipers[key] = {}
            for mark in chapter["marks"]:
                target = mark["part"]
                endpoints = chord(segments[target], mark["axis"], mark["atMm"])
                result = endpoint_error(endpoints, actual["calipers"][mark["id"]], LIMIT, pose)
                measures[mark["id"]] = result
                reference_calipers[key][mark["id"]] = {
                    "endpointsMm": endpoints,
                    "lengthMm": result["referenceLengthMm"],
                }
            sample = chapter.get("doppler")
            gate = self.verify_gate(sample, pose, segments) if sample else {}
            beam, contact = (np.asarray(pose[field]) for field in ("beam", "contact"))
            errors = []
            for skin in (self.references["skin-contact"], self.display_skin):
                (error,) = outer_contact_offsets(
                    skin[0] / VOXEL_MM, skin[1], [contact / VOXEL_MM], [beam]
                )
                errors.append(abs(float(error)))
            results[key] = {
                **chapter_references[key],
                "limitMm": LIMIT,
                "savedFrame": SAVED,
                "contours": contours,
                "calipers": measures,
                "gate": gate,
                "skinContactResidualMm": errors,
                "pass": all(v["pass"] for v in (*contours.values(), *measures.values()))
                and max(errors) <= LIMIT
                and gate.get("pass", True),
            }
        return {
            "pass": all(row["pass"] for row in results.values()),
            "limitMm": LIMIT,
            "frame": "z-anatomy-duplex RAS mm",
            "chapters": results,
            "calipers": reference_calipers,
            "referenceMethod": "Independent raw atlas triangle cuts; replayed daughter separation where applicable.",
            "sourceManifestSha256": ATLAS_MANIFEST_DIGEST,
            "stageGeometrySha256": GEOMETRY_DIGEST,
            "stageBindingsSha256": BINDINGS_DIGEST,
            "atlasMembers": self.atlas_digests,
        }

    @staticmethod
    def verify_gate(sample, pose, segments):
        delta = np.asarray(sample["gateVoxel"]) - pose["contact"]
        lateral, depth = (float(delta @ pose[axis]) for axis in ("width", "beam"))
        normal = np.cross(pose["width"], pose["beam"])
        off_plane = abs(float(normal @ delta))
        axis = unit(np.subtract(*sample["centerlineVoxel"][::-1]))
        angle = float(np.degrees(np.arccos(np.clip(abs(axis @ pose["beam"]), 0, 1))))
        half_gate = sample["lengthMm"] / 2
        try:
            (lo, hi) = chord(segments[sample["lumen"]], "depth", lateral, inside=depth)
            margin = min(depth - half_gate - lo[1], hi[1] - depth - half_gate)
        except ValueError:
            margin = None
        return {
            "lumen": sample["lumen"],
            "angleDeg": angle,
            "offPlaneMm": off_plane,
            "gateToWallMarginMm": margin,
            "pass": off_plane < 1e-4
            and margin is not None
            and margin > 0
            and (sample["colorOnly"] or angle <= 60 + 1e-8)
            and abs(lateral) < pose["fieldWidthMm"] / 2
            and half_gate < depth < pose["fieldDepthMm"] - half_gate,
        }

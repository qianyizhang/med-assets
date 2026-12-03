"""Expand version 2 authoring records into the frozen Worked declaration format."""

import json
import re

from . import schema

VECTOR_FIELDS = {"contact", "width", "beam"}
POSE_FIELDS = VECTOR_FIELDS | {
    "degrees",
    "fieldDepthMm",
    "fieldWidthMm",
    "lensRadiusMm",
    "probeWidthMm",
    "sectorHalfAngleDeg",
}
RASTER_TEMPLATE = re.compile(r"[a-zA-Z0-9_./-]*\{frame(?::02d)?\}[a-zA-Z0-9_./-]*")
PART_FIELDS = {
    "id",
    "label",
    "file",
    "ref",
    "sha256",
    "bytes",
    "tissue",
    "displayOnly",
    "color",
    "opacity",
}
OPTIONAL_PART_FIELDS = {"skin", "tint", "meshToVoxel", "overlayPartitions", "pose"}


def checked_pose(pose):
    if not isinstance(pose, dict) or not (
        VECTOR_FIELDS | {"fieldWidthMm", "fieldDepthMm"} <= pose.keys() <= POSE_FIELDS
    ):
        raise ValueError("Compact acquisition needs a saved pose with known fields")
    for name, value in pose.items():
        if name in VECTOR_FIELDS:
            if not isinstance(value, list) or len(value) != 3 or not all(map(schema.finite, value)):
                raise ValueError(f"Invalid compact acquisition pose vector: {name}")
        elif not schema.finite(value):
            raise ValueError(f"Invalid compact acquisition pose number: {name}")
    schema.check_pose(pose)
    return pose


def pose_rows(table, defaults, keys, *, leading=0):
    if not isinstance(table, dict) or table.keys() != keys:
        raise ValueError("Invalid compact acquisition table fields")
    fields, rows = table["fields"], table["rows"]
    if (
        not isinstance(fields, list)
        or not all(isinstance(key, str) and key in defaults for key in fields)
        or len(set(fields)) != len(fields)
    ):
        raise ValueError("Compact acquisition table columns must be unique saved-pose fields")
    if (
        not isinstance(rows, list)
        or not rows
        or any(not isinstance(row, list) or len(row) != len(fields) + leading for row in rows)
    ):
        raise ValueError("Compact acquisition rows must match their columns")
    return [checked_pose(defaults | dict(zip(fields, row[leading:], strict=True))) for row in rows]


def raster_frames(table, defaults):
    poses = pose_rows(table, defaults, {"fields", "rows", "source", "scan", "overlay"}, leading=1)
    names = [row[0] for row in table["rows"]]
    if any(type(frame) is not int or frame < 0 for frame in names) or len(set(names)) != len(names):
        raise ValueError("Compact raster source frames must be unique nonnegative integers")
    source = schema.slug(table["source"])
    for key in ("scan", "overlay"):
        template = table[key]
        if (
            not isinstance(template, str)
            or template.startswith("/")
            or not RASTER_TEMPLATE.fullmatch(template)
        ):
            raise ValueError(
                f"Compact raster {key} must be a relative path containing one frame placeholder"
            )
    return [
        {
            "source": source,
            "frame": frame,
            "pose": pose,
            "scan": table["scan"].format(frame=frame),
            "overlay": table["overlay"].format(frame=frame),
        }
        for frame, pose in zip(names, poses, strict=True)
    ]


def expand_chapter(chapter):
    if not isinstance(chapter, dict):
        raise ValueError("Expected a compact acquisition chapter object")
    if "probeTimeline" in chapter:
        if "probePoses" in chapter or chapter.get("acquisition") != "runtime-slicer":
            raise ValueError("A compact probe timeline needs one runtime probe declaration")
        chapter = dict(chapter)
        table = chapter.pop("probeTimeline")
        if table.keys() != {"base", "fields", "rows"} or not set(table["fields"]) <= VECTOR_FIELDS:
            raise ValueError("A compact probe timeline may vary only contact and scan axes")
        base = dict(table["base"])
        probe = base.pop("probe")
        angle = base.pop("sectorHalfAngleDeg") if "lensRadiusMm" not in base else None
        poses = pose_rows(
            {"fields": table["fields"], "rows": table["rows"]},
            checked_pose(base),
            {"fields", "rows"},
        )
        chapter["probePoses"] = [
            dict(pose, probe=probe, **({"sectorHalfAngleDeg": angle} if angle is not None else {}))
            for pose in poses
        ]
    ct = chapter.get("ct")
    if "poseTimeline" in chapter:
        if chapter.get("acquisition") != "runtime-slicer" or "poses" in chapter or "ct" in chapter:
            raise ValueError(
                "A compact pose timeline requires a runtime acquisition without another timeline"
            )
        poses = pose_rows(
            chapter["poseTimeline"], checked_pose(chapter.get("pose")), {"fields", "rows"}
        )
        chapter = {
            ("poses" if key == "poseTimeline" else key): (poses if key == "poseTimeline" else value)
            for key, value in chapter.items()
        }
    if isinstance(ct, dict) and "frameTable" in ct:
        if chapter.get("acquisition") != "ct-raster" or "frames" in ct:
            raise ValueError(
                "A compact raster table requires a CT acquisition without another raster table"
            )
        frames = raster_frames(ct["frameTable"], checked_pose(chapter.get("pose")))
        chapter["ct"] = {
            ("frames" if key == "frameTable" else key): (frames if key == "frameTable" else value)
            for key, value in ct.items()
        }
    if "probeOffsetTimeline" in chapter:
        if (
            "probePoses" in chapter
            or chapter.get("acquisition") != "runtime-slicer"
            or "poses" not in chapter
        ):
            raise ValueError("A shared-axis probe timeline requires exact runtime crop poses")
        chapter = dict(chapter)
        table = chapter.pop("probeOffsetTimeline")
        if (
            not isinstance(table, dict)
            or table.keys() != {"aperture", "offsets"}
            or not isinstance(table["offsets"], list)
            or len(table["offsets"]) != len(chapter["poses"])
        ):
            raise ValueError("A probe offset must be declared for each crop frame")
        aperture = table["aperture"]
        if (
            not isinstance(aperture, dict)
            or VECTOR_FIELDS & aperture.keys()
            or not all(map(schema.finite, table["offsets"]))
        ):
            raise ValueError(
                "Probe offsets are finite displacements along the matching source-unit beam"
            )
        chapter["probePoses"] = [
            dict(
                aperture,
                width=pose["width"],
                beam=pose["beam"],
                contact=[
                    coordinate + offset * axis
                    for coordinate, axis in zip(pose["contact"], pose["beam"], strict=True)
                ],
            )
            for pose, offset in zip(chapter["poses"], table["offsets"], strict=True)
        ]
    return chapter


def expand_parts(table):
    if not isinstance(table, dict) or table.keys() != {"fields", "rows"}:
        raise ValueError("A compact mesh table needs named fields and rows")
    keys, rows = table["fields"], table["rows"]
    if (
        not isinstance(keys, list)
        or not all(isinstance(key, str) for key in keys)
        or len(keys) != len(set(keys))
        or not PART_FIELDS <= set(keys) <= (PART_FIELDS | OPTIONAL_PART_FIELDS)
        or not isinstance(rows, list)
        or not rows
        or any(not isinstance(row, list) or len(row) != len(keys) for row in rows)
    ):
        raise ValueError("Compact mesh rows must contain the registered mesh metadata")
    return [
        {
            key: value
            for key, value in zip(keys, row, strict=True)
            if value is not None or key not in OPTIONAL_PART_FIELDS
        }
        for row in rows
    ]


def load_visit(path):
    """Return the expanded declaration and exact SHA-256 of its authored file."""
    declaration, digest = schema.load_visit(path)
    if not isinstance(declaration, dict):
        raise ValueError("Expected a Worked visit declaration object")
    version = declaration.get("version")
    if type(version) is not int or version not in (1, 2):
        raise ValueError("Expected a version 1 or 2 Worked visit declaration")
    if version == 2:
        try:
            config = declaration["record"]["workedSlicer"]
            config["chapters"] = [expand_chapter(chapter) for chapter in config["chapters"]]
            if "partTable" in config:
                if "parts" in config:
                    raise ValueError("Use one compact mesh declaration")
                config["parts"] = expand_parts(config.pop("partTable"))
        except (KeyError, TypeError) as error:
            raise ValueError("Incomplete compact Worked visit declaration") from error
        declaration["version"] = 1
    return declaration, digest


def encoded(declaration):
    """Serialize authoring JSON with one line per frame row and inline vectors."""

    def literal(value):
        return json.dumps(value, ensure_ascii=False, allow_nan=False)

    def formatted(value, depth):
        pad = "  " * depth
        child = pad + "  "
        if isinstance(value, dict) and value:
            items = (
                f"{child}{literal(key)}: {formatted(item, depth + 1)}"
                for key, item in value.items()
            )
            return "{\n" + ",\n".join(items) + f"\n{pad}}}"
        if isinstance(value, list) and any(isinstance(item, (dict, list)) for item in value):
            items = (
                child + (formatted(item, depth + 1) if isinstance(item, dict) else literal(item))
                for item in value
            )
            return "[\n" + ",\n".join(items) + f"\n{pad}]"
        return literal(value)

    return (formatted(declaration, 0) + "\n").encode()

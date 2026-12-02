"""Verify Body Systems render receipt geometry and encode exact display frames."""

from io import BytesIO
from math import isclose, isfinite, sqrt
from struct import unpack

from .artifacts import repo_file, verify_bytes

DISPLAY_SIZE = (680, 560)


def _unit(vector):
    length = sqrt(sum(value * value for value in vector))
    if not length or not isfinite(length):
        raise ValueError("Invalid Body Systems camera direction")
    return tuple(value / length for value in vector)


def _same_vector(left, right):
    return len(left) == len(right) and all(
        isclose(a, b, rel_tol=0, abs_tol=1e-6) for a, b in zip(left, right, strict=True)
    )


def _dot(left, right):
    return sum(a * b for a, b in zip(left, right, strict=True))


def _center_offset_limit(axis, half_extents, fixed_bounds):
    if fixed_bounds:
        return 0
    spans = [abs(value) * extent for value, extent in zip(axis, half_extents, strict=True)]
    # Both extremes of every world axis are attained. The largest contribution
    # from a world axis is therefore centered. Only the remaining axes can shift
    # the midpoint of an oblique projection of the selected geometry.
    return sum(spans) - max(spans)


def _verify_view(plan, view, label):
    names = view["visible"]
    if (
        not names
        or len(names) != len(set(names))
        or ("include" in plan and set(names) != set(plan["include"]))
    ):
        raise ValueError(f"Visible geometry differs from the plan: {label}")
    bounds = view["bounds"]
    if (
        len(bounds) != 2
        or any(len(corner) != 3 for corner in bounds)
        or not all(isfinite(value) for corner in bounds for value in corner)
        or any(lo > hi for lo, hi in zip(*bounds, strict=True))
        or not any(lo < hi for lo, hi in zip(*bounds, strict=True))
    ):
        raise ValueError(f"Invalid Body Systems geometry bounds: {label}")
    if "bounds" in plan and not all(
        _same_vector(left, right) for left, right in zip(plan["bounds"], bounds, strict=True)
    ):
        raise ValueError(f"Geometry or pose bounds differ from the review: {label}")
    if view["frame"] != plan.get("frame", 1):
        raise ValueError(f"Pose frame differs from the plan: {label}")
    scale = view["orthographicScale"]
    if not isfinite(scale) or scale <= 0:
        raise ValueError(f"Invalid Body Systems camera scale: {label}")
    colors = [part["color"] for part in view["legend"]]
    if not colors or len(colors) != len(set(colors)):
        raise ValueError(f"Duplicate or missing legend colors: {label}")

    front = _unit(plan["front"])
    right = _unit((-front[1], front[0], 0))
    iso = _unit((front[0] + right[0], front[1] + right[1], front[2] + 1))
    lower, upper = plan.get("cameraBounds", bounds)
    center = tuple((lo + hi) / 2 for lo, hi in zip(lower, upper, strict=True))
    half_extents = tuple((hi - lo) / 2 for lo, hi in zip(lower, upper, strict=True))
    extent = 2 * max(half_extents)
    images = view["images"]
    if [frame["file"] for frame in images] != [
        f"{view['id']}-{angle}.png" for angle in ("iso", "ortho")
    ]:
        raise ValueError(f"Expected two ordered Body Systems images: {label}")
    for expectation, frame in zip((iso, front), images, strict=True):
        if not _same_vector(expectation, frame["direction"]):
            raise ValueError(f"View orientation differs from the plan: {label}/{frame['file']}")
        camera = frame["camera"]
        if len(camera) != 3 or not all(map(isfinite, camera)):
            raise ValueError(f"Invalid Body Systems camera position: {label}/{frame['file']}")
        offset = tuple(position - origin for position, origin in zip(camera, center, strict=True))
        distance = _dot(offset, expectation)
        if not isclose(distance, extent * 5, rel_tol=1e-6, abs_tol=1e-6):
            raise ValueError(
                f"Body Systems camera position differs from its geometry fit: {label}/{frame['file']}"
            )
        x, y, z = expectation
        screen_right = _unit((-y, x, 0))
        rx, ry, _ = screen_right
        screen_up = (-z * ry, z * rx, x * ry - y * rx)
        tolerance = 1e-6 * max(1, extent)
        for axis in (screen_right, screen_up):
            limit = _center_offset_limit(axis, half_extents, "cameraBounds" in plan)
            if abs(_dot(offset, axis)) > limit + tolerance:
                raise ValueError(
                    f"Body Systems camera is off-center from its projected geometry: {label}/{frame['file']}"
                )


def verify_scene_receipt(folder, job, record):
    """Check planned mesh selection, geometry bounds, camera pairs and actual PNG hashes."""
    inputs = [{key: source[key] for key in ("path", "sha256")} for source in job["inputs"]]
    if record["id"] != job["id"] or record["inputs"] != inputs:
        raise ValueError(f"Body Systems inputs differ from the plan: {folder}")
    if record["transforms"] != "source world transforms; no display placement edits":
        raise ValueError(f"Unexpected placement edits in Body Systems receipt: {folder}")
    if [view["id"] for view in record["views"]] != [view["id"] for view in job["views"]]:
        raise ValueError(f"Body Systems view list differs from the plan: {folder}")
    for plan, view in zip(job["views"], record["views"], strict=True):
        _verify_view(plan, view, f"{folder.name}/{view['id']}")
        for frame in view["images"]:
            path = repo_file(folder, frame["file"])
            raw = path.read_bytes()
            verify_bytes(raw, {"path": str(path), "sha256": frame["sha256"], "bytes": len(raw)})
            if (
                len(raw) < 24
                or raw[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
                or unpack(">II", raw[16:24]) != DISPLAY_SIZE
            ):
                raise ValueError(f"Unexpected Body Systems PNG format or dimensions: {path}")


def encode_display_frame(source):
    """Decode a verified PNG and encode the issued WebP settings."""
    from PIL import Image

    with Image.open(BytesIO(source)) as image, BytesIO() as buffer:
        if image.format != "PNG" or image.size != DISPLAY_SIZE:
            raise ValueError(f"Expected a {DISPLAY_SIZE[0]} by {DISPLAY_SIZE[1]} Body Systems PNG")
        image.load()
        image.save(buffer, format="WEBP", quality=82, method=6)
        return buffer.getvalue()


def verify_colon_audit(audit, *, allow_legacy=False):
    colon = audit["parts"]["colon"]
    counts = colon.get("componentVoxelCounts6")
    gap = colon.get("largestComponentsMinimumVoxelCentreMm")
    if allow_legacy and counts is None and gap is None:
        return
    if (
        not isinstance(counts, list)
        or len(counts) < 2
        or any(type(count) is not int or count <= 0 for count in counts)
        or counts != sorted(counts, reverse=True)
        or len(counts) != colon["components6"]
        or sum(counts) != colon["voxels"]
        or type(gap) not in (int, float)
        or not isfinite(gap)
        or gap < 0
    ):
        raise ValueError("Invalid colon component measurements")

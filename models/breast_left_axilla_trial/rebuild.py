"""Rebuild the provisional anatomy in the unposed left HRA frame."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "experiments/ultrasound-sweep"))

from breast_anatomy import AnteriorSurface

MM = 1.5
# The worked left capsule station in native RAS. The orthogonal marker follows
# the worked long axis, and the common node centre is 16 mm from physical skin.
BEAM = np.array([.2970403191899449, -.9548248711355463, .00874724165226973])
MARKER = np.array([.7328748325282549, .23384613424200404, .6389135038068556])


def sources():
    result = {}
    for name, pin in json.loads((HERE / "inputs.json").read_text()).items():
        raw = (REPO / pin["path"]).read_bytes()
        if len(raw) != pin["bytes"] or hashlib.sha256(raw).hexdigest() != pin["sha256"]:
            raise ValueError(f"Changed source mesh: {pin['path']}")
        vertices, faces = map(int, np.frombuffer(raw, "<u4", 2))
        result[name] = (
            np.frombuffer(raw, "<f4", 3 * vertices, 8).reshape(-1, 3).astype(float) * MM,
            np.frombuffer(raw, "<u4", 3 * faces, 8 + 12 * vertices).reshape(-1, 3),
        )
    return result


def extend_gland(points, surface, pectoralis, fat, right_tail):
    """Stretch the lateral superior mantle along skin depth, tapering distally."""
    xz = points[:, [0, 2]]
    direction = np.array([-.26, np.sqrt(1 - .26**2)])
    cross = direction[::-1] * [-1, 1]
    along, across = (xz - [-99., 426.]) @ direction, (xz - [-99., 426.]) @ cross
    rise = np.clip(along / 36, 0, 1)
    weight = rise**2 * (3 - 2 * rise) * np.exp(-.5 * (across / 15)**2)
    # Bound the stretch by the reviewed right trial's reach beyond its mantle
    # and keep the base transition inside the measured worked-fat span.
    reach = (right_tail[:, 2].max() - fat[:, 2].min()) * .385
    active = weight > 1e-9
    moved = points.copy()
    moved[:, [0, 2]] += (reach * weight)[:, None] * direction
    before = np.array([surface.contact(x, z)[1] for x, z in xz[active]])
    crossed = moved[active][:, [0, 2]]
    after = np.array([surface.contact(x, z)[1] for x, z in crossed])
    depth = before - points[active, 1]
    target = after - depth * (1 - .54 * weight[active])
    # Keep the extension between the anterior skin and the muscle bed.
    # A monotone compression retains shell thickness in the narrow fold.
    muscle = np.array([layer[1] if (layer := pectoralis.extrema(x, z)) else -39.
                       for x, z in crossed])
    lower, upper = muscle + 3., after - 5.
    if np.any(lower >= upper):
        raise ValueError("No depth remains between the pectoralis and skin")
    middle = (lower + upper) / 2
    radius = (upper - lower) / 2
    fit = middle + radius * np.tanh((target - middle) / radius)
    strength = np.minimum(1., weight[active] * 4)
    moved[active, 1] = (1 - strength) * target + strength * fit
    return moved


def fit_posterior(points, faces, center, span):
    # Mirror the source, then independently fit each donor's span and centre
    # to the unposed fold. Reverse winding once for the reflected frame.
    mirrored = points * [-1, 1, 1]
    local = mirrored - (mirrored.max(0) + mirrored.min(0)) / 2
    return local * (np.asarray(span) / np.ptp(local, axis=0)) + center, faces[:, ::-1]


def build():
    donors = sources()
    skin = AnteriorSurface(*donors["torso"])
    gland, gland_faces = donors["gland"]
    grown = extend_gland(gland, skin, AnteriorSurface(*donors["pectoralis"]),
                         donors["fat"][0], donors["right-tail"][0])
    contact = skin.contact(-165., 525.)
    node = contact + 16 * BEAM
    basis = np.column_stack((MARKER, np.cross(BEAM, MARKER), BEAM))
    capsule, capsule_faces = donors["capsule"]
    hilum, hilum_faces = donors["hilum"]

    cortex = (capsule - node) @ basis
    u, v, depth = cortex.T
    depth -= 1.55 * np.exp(-((u - 1.9) / 6.2)**2 - (v / 3.1)**2) * np.clip(-depth / 3.8, 0, 1)
    inner = ((hilum - node) @ basis) * [.85, .76, .65] + [.65, -.20, .8]
    return {
        "left-extended-gland": (grown, gland_faces),
        "left-axillary-vein": fit_posterior(*donors["vein"], node + 10 * BEAM, [26, 8, 34]),
        "left-axillary-artery": fit_posterior(*donors["artery"], node + 19 * BEAM, [37, 8, 36]),
        "left-deep-muscle": fit_posterior(*donors["muscle"], [-135, -66., 513.], [74, 16, 82]),
        "left-abnormal-capsule": (cortex @ basis.T + node, capsule_faces),
        "left-abnormal-hilum": (inner @ basis.T + node, hilum_faces),
    }


def rebuild(output):
    output.mkdir(parents=True, exist_ok=True)
    for name, (points, faces) in build().items():
        with (output / f"{name}.mesh").open("xb") as stream:
            stream.write(np.asarray([len(points), len(faces)], "<u4").tobytes())
            stream.write((points / MM).astype("<f4").tobytes())
            stream.write(faces.astype("<u4").tobytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    rebuild(parser.parse_args().output)

"""Run and bind the checked local C++ contraction solver."""
import ctypes as c
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, _imaging

from duct_constraints import axes, source_guards
from rebuild import concatenate

ARRAY = c.c_void_p
INTEGER = c.c_int
TRIANGLE_CAP = 12000

def image_buffer(width, height):
    if sys.platform != "darwin" or c.sizeof(ARRAY) != 8:
        raise ValueError("Use the sealed 64-bit macOS Pillow ABI")
    image = Image.new("L", (width, height))
    native = c.CDLL(_imaging.__file__)
    raw = c.pythonapi.PyCapsule_GetPointer
    raw.argtypes = [c.py_object, c.c_char_p]
    raw.restype = ARRAY
    pointer = raw(image.im.ptr, b"Pillow Imaging")
    xsize, ysize = (INTEGER * 2).from_address(pointer + 16)
    if (xsize, ysize) != (width, height):
        raise ValueError("Pillow Imaging geometry ABI changed")
    rows = ARRAY.from_address(pointer + 32).value
    addresses = (ARRAY * height).from_address(rows)
    image.putpixel((2, 3), 113)
    if c.c_uint8.from_address(addresses[3] + 2).value != 113:
        raise ValueError("Pillow row storage ABI changed")
    draw = native.ImagingDrawPolygon
    draw.argtypes = [ARRAY, INTEGER, ARRAY, ARRAY, INTEGER, INTEGER, INTEGER, ARRAY]
    draw.restype = INTEGER
    triangle = [(0, 2), (6, 4), (2, 8)]
    packed = (INTEGER * 6)(*(coordinate for point in triangle for coordinate in point))
    ink = INTEGER(255)
    image.putpixel((2, 3), 0)
    if draw(pointer, 3, packed, c.byref(ink), 1, 0, 0, None) != 0:
        raise ValueError("Cannot use Pillow's ordinary polygon rasterizer")
    reference = Image.new("L", (width, height))
    ImageDraw.Draw(reference).polygon(triangle, fill=255)
    if not np.array_equal(np.asarray(reference), np.asarray(image)):
        raise ValueError("Pillow polygon self-test differs from the owning runtime")
    image.paste(0, (0, 0, width, height))
    return image, native, pointer, rows, c.cast(draw, ARRAY)



def contiguous(value, dtype):
    return np.ascontiguousarray(value, dtype=dtype)



def solver_input(stock, dense, frames, poses, papilla):
    source_summary, shells, quadrics, locks, plane_classes = source_guards(
        stock, dense, frames, poses, papilla
    )
    dense_points, dense_faces = dense
    points, faces = concatenate([(shell.points, shell.faces) for shell in shells])
    lock = np.concatenate(locks).astype(np.uint8)
    planes = np.concatenate(plane_classes, axis=0)
    plane_masks = (planes[:, 0].astype(np.uint8) | (planes[:, 1].astype(np.uint8) << 1))
    packed_quadrics = np.concatenate(quadrics, axis=0)
    positions = []
    reference = []
    extents = []
    for basis in axes():
        source_xy = np.einsum("vi,ji->vj", dense_points, basis) * 12
        endpoint_xy = np.einsum("vi,ji->vj", points, basis) * 12
        origin = np.floor(np.minimum(source_xy.min(0), endpoint_xy.min(0))) - 4
        end = np.ceil(np.maximum(source_xy.max(0), endpoint_xy.max(0))) + 5
        sizes = (end - origin).astype(np.int32)
        reference.append(source_xy - origin)
        positions.append(endpoint_xy - origin)
        extents.append(sizes)
    return (
        source_summary,
        dict(points=contiguous(points, "<f8"), faces=contiguous(faces, "<i4"),
             quadrics=contiguous(packed_quadrics, "<f8"), locks=contiguous(lock, "u1"),
             planes=contiguous(plane_masks, "u1"), densePointCount=len(dense_points),
             denseFaces=contiguous(dense_faces, "<i4"), denseProjections=contiguous(reference, "<f8"),
             sizes=contiguous(extents, "<i4"), currentProjections=contiguous(positions, "<f8")),
    )



def reduce_one(library_path: Path, data):
    points = data["points"]
    faces = data["faces"]
    width, height = data["sizes"].max(axis=0).tolist()
    image, native, image_pointer, rows, draw = image_buffer(width, height)
    library = c.CDLL(str(library_path))
    reduce = library.reduce
    reduce.restype = INTEGER
    reduce.argtypes = (
        [INTEGER, INTEGER] + [ARRAY] * 5 + [INTEGER, INTEGER] + [ARRAY] * 2
        + [INTEGER] + [ARRAY] * 5 + [INTEGER] * 3 + [ARRAY] * 2
    )
    output = np.empty_like(faces)
    stats = np.zeros(16, dtype=np.int64)
    ptr = {name: value.ctypes.data for name, value in data.items() if isinstance(value, np.ndarray)}
    selected = reduce(
        len(points), len(faces), ptr["points"], ptr["faces"], ptr["quadrics"], ptr["locks"], ptr["planes"],
        data["densePointCount"], len(data["denseFaces"]), ptr["denseFaces"], ptr["denseProjections"],
        len(data["sizes"]), ptr["sizes"], ptr["currentProjections"],
        draw, image_pointer, rows, width, height, TRIANGLE_CAP, output.ctypes.data, stats.ctypes.data,
    )
    # The native image and drawing library stay alive through the C++ call.
    del image, native
    return selected, output[:max(selected, 0)], dict(zip(
        ("considered", "closedLinkRejected", "orientationRejected", "crossingRejected",
         "roundedGuardRejected", "integerGuardRejected", "halfGuardRejected", "accepted",
         "globalReconsiderations"), map(int, stats), strict=False
    ))


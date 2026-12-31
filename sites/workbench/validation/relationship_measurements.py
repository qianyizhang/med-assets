"""Measure named violations and protected sites against the registered reference grid."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from functools import cached_property

import numpy as np
from scipy import ndimage

from assetkit.anatomy.relationships import Measurement
from assetkit.occupancy import Grid, Occupancy, components
from assetkit.solids import Solid, measure
from med_assets.ultrasound.validation.relationships import Rule
from sites.workbench.volumetric import RegionalBundle

from .audit_occupancy import digest
from .bake_regional_volumes import unpack
from .raster import Raster


@dataclass(frozen=True)
class Role:
    solid: Solid
    support: Occupancy


def part(study: RegionalBundle, grid: Grid, raster: Raster, key: str, name: str) -> Role:
    v, f = unpack(study.read(key), key)
    solid = Solid.from_mesh(grid.frame, v, f)
    cells = raster.mask(v, f, np.asarray(grid.origin), np.asarray(grid.spacing), grid.dims)
    return Role(solid, Occupancy.from_mask(grid, name, cells))


def local_mask(part: Occupancy):
    grid = np.zeros(part.grid.dims[::-1], bool)
    grid[part.slices] = part.mask
    return grid


def signature(body, mask) -> str:
    """Independent of source triangle and vertex ordering."""
    xyz = np.round(body.to_mesh64().vert_properties[:, :3], 6).astype("<f8")
    xyz[xyz == 0] = 0
    return digest(np.unique(xyz, axis=0).tobytes() + np.packbits(mask).tobytes())


def groups_at(mask, anchor):
    """Keep the sampler's remote islands separate from the designated contact."""
    groups, n = ndimage.label(mask, np.ones((3, 3, 3)))
    matched = np.unique(groups[anchor & mask])
    return np.isin(groups, matched), len(matched), n


@dataclass
class Site:
    main: object
    native: np.ndarray
    area_id: str


@dataclass
class Pair:
    rule: Rule
    a: Role
    b: Role

    @cached_property
    def contact(self):
        return self.a.solid.intersection(self.b.solid)

    @cached_property
    def samples(self):
        if self.rule.kind == "origin":
            return local_mask(self.a.support.interface(self.b.support))
        return local_mask(self.a.support.shared(self.b.support))

    def anchor(self, raster: Raster):
        """Locate the gold attachment once. The first cord is rooted at (0,10,2) mm."""
        pieces = [s for s in self.contact.decompose() if s.volume() > 0]
        if self.rule.name == "first-insertion":
            root = np.array([0.0, 10.0, 2.0])

            def at_root(s):
                lo, hi = np.array(s.bounding_box()).reshape(2, 3)
                return bool(np.all((lo <= root) & (root <= hi)))

            [main] = [s for s in pieces if at_root(s)]
        else:
            main = max(pieces, key=lambda s: s.volume())
        if self.rule.kind == "origin":
            native = self.samples
        else:
            mesh = main.to_mesh64()
            grid = self.a.support.grid
            native = raster.mask(
                mesh.vert_properties[:, :3],
                mesh.tri_verts,
                np.array(grid.origin),
                np.array(grid.spacing),
                grid.dims,
            )
            native &= self.samples
        if not native.any():
            raise ValueError(f"Reference site lacks a sampled anchor: {self.rule.name}")
        return Site(main, native, signature(main, native))

    def at_site(self, site: Site):
        # Match with the actual frozen geometry, never the largest candidate blob.
        known = []
        residual = []
        for piece in self.contact.decompose():
            if piece.volume() <= 0:
                continue
            overlap = measure(piece ^ site.main).mm3
            (known if overlap > 0 else residual).append(piece)
        joined, groups, _ = groups_at(self.samples, site.native)
        status = "intact"
        if not known:
            # A common cap can become a pure seam with zero shared interior.
            if (
                self.rule.kind == "origin"
                and groups
                and not residual
                and self.a.solid.body.min_gap(self.b.solid.body, 1.0) == 0
            ):
                status = "changed"
            else:
                status = "lost"
        elif len(known) > 1:
            # Additional disconnected source pieces never get a free exemption.
            known.sort(key=lambda x: -x.volume())
            residual.extend(known[1:])
            status = "changed"
        elif groups != 1 or signature(known[0], joined) != site.area_id:
            status = "changed"
        body = type(self.contact)()
        for component in residual:
            body = body + component
        return body, self.samples & ~joined, status

    def measure(self, site: Site | None, exposure: frozenset[str]) -> Measurement:
        grid = self.a.support.grid
        state = "intact"
        if self.rule.kind == "contain":
            body = self.a.solid.body - self.b.solid.body
            mask = local_mask(self.a.support) & ~local_mask(self.b.support)
        elif site is not None:
            body, mask, state = self.at_site(site)
        else:
            body, mask = self.contact, self.samples
        geom = measure(body)
        native = components(mask)
        return Measurement(
            mm3=geom.mm3,
            cells=native.cells,
            pieces=len(geom.pieces),
            groups=len(native.corners),
            faces=len(native.faces),
            location=signature(body, mask),
            site=state,
            exposure=exposure,
            grid=digest(repr(grid).encode()),
            available=bool(self.a.support.cells and self.b.support.cells),
        )


def record(m: Measurement):
    return {**asdict(m), "exposure": sorted(m.exposure)}

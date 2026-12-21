"""Loft an anterior thymic landmark and extend both fitted lung apices."""

import numpy as np
from fit_surface import boundary, closed, smooth, solid
from scipy.interpolate import PchipInterpolator

LUNG = "thorax-lungs"
TY = "thymus"


def section(rows, shape):
    a = np.array(rows)
    it = PchipInterpolator(a[:, 0], a[:, 1:])
    theta = 2 * np.pi * np.arange(48) / 48
    circ = np.stack((np.cos(theta), np.sin(theta)), axis=1)
    return closed([shape(t, *it(t), circ) for t in np.linspace(a[0, 0], a[-1, 0], 46)])


def thymus():
    def cross(z, x, y, w, h, q):
        a, b = q.T
        X = x + w * a + 1.24 * smooth((-x - w * a) / 5.2)
        Y = y + h * b * (1 - 0.27 * a) + 0.35 * np.exp(-(((X + 2) / 2.3) ** 2)) - 0.023 * X * X
        return np.stack((X, Y, np.full_like(X, z)), axis=1)

    return section(
        [
            [58.8, 1.9, 10, 0.5, 0.18],
            [59.7, 2.55, 10.16, 3.11, 1.22],
            [60.8, 2.36, 10.15, 4.6, 1.86],
            [62.7, 1.23, 9.85, 6.43, 2.03],
            [64, 0.44, 9.55, 6.77, 2.22],
            [65.2, 0.33, 9.11, 6.21, 2.17],
            [66.8, 0.26, 8.27, 5.45, 1.94],
            [68, 0.02, 7.75, 3.65, 1.11],
            [68.89, 0, 7.15, 0.75, 0.18],
        ],
        cross,
    )


def apex(sign):
    def cross(z, x, y, w, h, q):
        a, b = q.T
        X = (x + w * a - 0.17 * h * b) * sign
        Y = y + h * b * (1 + 0.04 * a)
        if sign < 0:
            # Emboss the ductal bed into the medial aspect of the left apex.
            medial = 0.21 * np.logaddexp(0, (X + 10.66 + 0.42 * Y) / 0.21)
            X -= medial * 0.86 * smooth((z - 60.1) / 2.15)
        return np.stack((X, Y, np.full_like(X, z)), axis=1)

    if sign < 0:
        rows = [
            [58.8, 11.8, -2, 0.65, 0.67],
            [60.35, 11.72, -2, 3.6, 4.55],
            [62.1, 11.49, -1.72, 4.08, 4.95],
            [64.25, 11.01, -1.48, 3.52, 4.56],
            [65.5, 10.54, -1.6, 2.84, 3.71],
            [66.5, 9.93, -1.6, 0.95, 1.15],
            [66.65, 9.94, -1.62, 0.2, 0.25],
        ]
    else:
        rows = [
            [58.5, 10.4, 0.0, 1, 1.4],
            [60.5, 10.36, 0.1, 4.35, 5.97],
            [62.45, 10.2, 0.08, 4.71, 6.12],
            [64.25, 9.85, -0.1, 4.04, 5.6],
            [65.5, 9.15, -0.66, 3.1, 4.3],
            [66.5, 8.82, -1.1, 1.55, 2.1],
            [66.8, 8.71, -1.31, 0.18, 0.31],
        ]
    return section(rows, cross)


def surroundings(m):
    # Add the apices above z = 58.5 mm, preserving the four-chamber section.
    a, b = apex(-1), apex(1)
    m[LUNG] = boundary(solid(m[LUNG]) + solid(a) + solid(b))
    m[TY] = thymus()
    return [LUNG, TY]

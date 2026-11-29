"""Open media used in the portable ultrasound viewers."""

GALLERY_MEDIA_LICENSES = frozenset({"CC0 1.0", "CC BY 2.0", "CC BY 4.0", "CC BY-SA 3.0"})


def gallery_reference(reference):
    """Preserve the source and terms when a comparison is citation-only."""
    if reference["license"] in GALLERY_MEDIA_LICENSES:
        return reference
    return {key: value for key, value in reference.items() if key not in ("path", "poster")}

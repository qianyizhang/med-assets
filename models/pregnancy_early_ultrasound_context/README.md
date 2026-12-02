# Static seven-week ultrasound context

The `pregnancy-early` standalone sweep uses two distinct native display exteriors from
the same authored analytic model. The case is `authored-pregnancy-7-weeks` with the
original right-handed maternal RAS origin and 1.5 mm scene units.

- **Cardiac region · r01.** The original zero surface, reproduced at its 0.075 mm
  extraction pitch. Frame 48 links the small internal region in the embryo to its
  magnified colored section for static location.
- **Maternal bladder · r02.** The unchanged analytic bladder field, evaluated at
  1.6 mm extraction pitch instead of the original 0.8 mm. Frame 12 relates its
  shallow exterior to the deeper uterus in the full field. The magnified crop
  excludes it.

Run `python models/pregnancy_early_ultrasound_context/rebuild.py DESTINATION` with
`experiments/ultrasound-sweep` on `PYTHONPATH` and the ordinary sweep build
dependencies. The recipe verifies the source files, sampling recipe, and exact
export identities before writing to a fresh destination. Extraction pitch is
independent of the shared scene units and the existing simulated scans.

The original dense bladder remains in Gallery Discovery for its saved worked
playback. Its exact byte identity stays in the replay ledger. The independently
reviewed scope is exterior orientation in these two saved stops. Clinical
measurement, motion, rate and physiology are outside that scope. The torso and
gestational rim have separate teaching and asset obligations.

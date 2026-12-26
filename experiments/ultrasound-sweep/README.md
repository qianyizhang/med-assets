# Ultrasound case sources and acquisition replay

Use [Guides and Scanner](../../sites/workbench/README.md) for current teaching and regional authoring. This directory retains [Worked case records, evidence and simulations](cases/README.md), source reconstruction and the [3D modeling standard](../../docs/gallery/use-cases/ultrasound-anatomy.md#3d-modeling-standard-for-sweeps-and-tours) for those acquisitions. The legacy player, tour builders and Development dashboard generator are retired. The installed snapshot remains available for replay.

Start [Development on demand](../../sites/workbench/README.md#build-and-serve). Open the [local tour](http://127.0.0.1:8874/index.html) for abdomen, thyroid, carotid, breast and pregnancy. The [bilateral carotid duplex exam](http://127.0.0.1:8874/carotid-survey/) adds gated velocity measurements and a reconstructed volume from recorded transverse sections. The [pregnancy sequence](http://127.0.0.1:8874/index.html?sweep=pregnancy-early) includes eleven sweeps across four gestational windows. The stage links open the early pregnancy, first-trimester anatomy, mid-trimester survey and third-trimester sequences. The probe, patient and imaging field occupy one 3D scene, with simulated and acquired ultrasound images below. The camera orbits the selected organ or the named region of a larger vessel. **Oblique**, **Axial**, **Coronal** and **Sagittal** set the 3D viewing direction. Select a preset again after orbiting to restore its framing. Changing the camera preserves the selected ultrasound frame and torso opacity.

Choose [Tours](http://127.0.0.1:8874/tours/index.html) to play an entire visit, scrub its acquisitions and return from an impression to the measured frame. [Worked cases](http://127.0.0.1:8874/cases/index.html) contains companion plates and acquired examples. [Case packages and verification](cases/README.md)

Scrub the timeline, play the sweep, or jump directly to a named reference tick. **Anatomy overlay** identifies the tissue intersected by that plane, using CT labels, atlas surfaces or the pregnancy model’s tissue boundaries. Each acquired image retains its own subject, scale and orientation. Differences in plane, level and crop are identified on the card or in Sources. **Keyframe assets** groups the current frame into 3D anatomy, simulated scan and acquired ultrasound. Open **Related anatomy** on a supported sweep for additional acquired views and their credits. Returning to the tour preserves the selected frame. Use the inspector for [motion and B-mode review](../../docs/gallery/use-cases/ultrasound-anatomy.md#development-review). [Full tour specification](../../docs/gallery/use-cases/ultrasound-anatomy.md) · [Reference records](research/README.md)

## Teaching and Development

Use [Workbench](../../sites/workbench/README.md) for the current study and the frozen snapshot. The [Library](../../reviews/ultrasound/README.md) resolves its admitted exports directly.

## Review a renderer change

Use [matched regional controls](../../sites/workbench/README.md#check-both-launchers), including saved planes, sweep order, seed, console settings and orientation. The [offline deck](../../sites/anatomy-gallery/README.md#ultrasound-anatomy) keeps keyboard review and local annotations. Submit selected shareable comparisons as PR artifacts against the tested revision.

## Replay

For the original player use the [assembly checkout](https://github.com/qianyizhang/med-assets/blob/5af68c199e870b62150b834400df795bb250399d/experiments/ultrasound-sweep/README.md#replay) at `5af68c19` with its matching inputs. The [earlier procedure](https://github.com/qianyizhang/med-assets/blob/929a07962b4aca3a9fca6679009daf15d43fbdbf/experiments/ultrasound-sweep/README.md#replay) documents the inputs. For the frozen local release, use the revision in its source receipt. Keep the acquisition modules, clinical source records and supporting packages that named asset recipes still consume.

### Source and authoring dispositions

| Input or demand | Owner and disposition |
| --- | --- |
| s1233 Workshop case | CT, masks, geometry fitted from the body surface, probe poses, B-mode and overlays remain with the acquisition recipes and their receipts. The liver scene uses its existing exact voxel-grid export. Workshop GLBs independently owned by Gallery or Body Systems need their own reader evidence. [Case input identities](../../assemblies/workshop-s1233/inputs.json) |
| s1127 neck and endocrine reference candidates | The thyroid and common-carotid sweeps sample the s1127 CT and masks. The s0189 thyroid and endocrine locator retain their standalone review and replay scope. [Thyroid and carotid replay](#replay) · [Endocrine locator](../../assemblies/endocrine-locator/) |
| Breast and axilla | The mammary package supplies the named breast anatomy. Both routes and the axillary model use the hash-pinned female HRA skin as an external recipe input. Posterior tissue layers, the modeled axillary node, and compression stay with the acquisition recipes. [Breast geometry](breast_anatomy.py) · [Axillary geometry](axilla_anatomy.py) |
| Pregnancy and cardiac | Gestational anatomy and the current echo heart are generated by their owning recipes. The standalone fetal study and earlier cardiac volumes retain their replay and review uses. [Gestational recipe](gestational_anatomy.py) · [Cardiac replay](cardiac/README.md#local-replay) |
| Shared probe geometry | Curved, linear, phased-array and endocavitary props remain with their authored scenes until there is a reusable export with a footprint and coordinate frame. [Shared sweep geometry](geometry.py) |
| Remaining teaching geometry | Hepatic-vein junctions, bile duct and modeled vascular disease, neck nodules and plaque, breast lesions and axillary context, fetal stages, and cardiac valves need their own geometry and teaching evidence where the learner task requires it. |

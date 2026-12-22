"""Replay a Blender material presentation on a pinned, animated GLB."""

from .glb import buffer_view_bytes, decode_single_buffer, encode, pack_buffer_view


def _apply_material(scene, donor, meshes, tex_coord):
    if len(donor["materials"]) != 1 or len(donor["images"]) != 3:
        raise ValueError("Expected one baked material with three embedded maps")
    material = donor["materials"][0]
    pbr = material["pbrMetallicRoughness"]
    maps = [material["normalTexture"], pbr["baseColorTexture"], pbr["metallicRoughnessTexture"]]
    for texture in maps:
        texture["texCoord"] = tex_coord

    materials = [material]
    targets = set(meshes)
    applied = set()
    for mesh in scene["meshes"]:
        for draw in mesh["primitives"]:
            if mesh["name"] in targets:
                if f"TEXCOORD_{tex_coord}" not in draw["attributes"]:
                    raise ValueError(f"Requested UV set missing on {mesh['name']}")
                applied.add(mesh["name"])
                draw["material"] = 0
            else:
                original = scene["materials"][draw["material"]]
                if original not in materials:
                    materials.append(original)
                draw["material"] = materials.index(original)
    if not targets or targets != applied:
        raise ValueError(f"Missing material targets: {sorted(targets - applied)}")
    return materials


def _insert_images(scene, binary, donor, images):
    # Blender writes the material's maps just after the first primitive's index view.
    first = scene["meshes"][0]["primitives"][0]
    index = scene["accessors"][first["indices"]]["bufferView"] + 1
    views = scene["bufferViews"]
    offset = views[index]["byteOffset"]
    result = bytearray(binary[:offset])
    embedded = []
    for image in donor["images"]:
        if "uri" in image or "bufferView" not in image:
            raise ValueError("Expected an embedded image")
        view = donor["bufferViews"][image["bufferView"]]
        image["bufferView"] = index + len(embedded)
        embedded.append(pack_buffer_view(result, view, buffer_view_bytes(images, view)))
    result.extend(b"\0" * (-len(result) % 4))
    for accessor in scene["accessors"]:
        if accessor["bufferView"] >= index:
            accessor["bufferView"] += len(embedded)
    for view in views[index:]:
        view["byteOffset"] += len(result) - offset
    views[index:index] = embedded
    result.extend(binary[offset:])
    scene["buffers"][0]["byteLength"] = len(result)
    return result


def present(data, maps, *, meshes, tex_coord):
    """Reuse the original motion, UVs and surfaces in the reviewed export order."""
    scene, binary = decode_single_buffer(data)
    donor, images = decode_single_buffer(maps)
    if set(scene) != {"asset", "scene", "scenes", "nodes", "animations", "materials",
                      "meshes", "accessors", "bufferViews", "buffers"}:
        raise ValueError("Expected a plain, untextured animation")
    materials = _apply_material(scene, donor, meshes, tex_coord)
    result = _insert_images(scene, binary, donor, images)
    # Key order and ASCII escaping are part of the issued Blender GLB's hash.
    document = {
        "asset": scene["asset"], "extensionsUsed": donor["extensionsUsed"],
        "scene": scene["scene"], "scenes": scene["scenes"], "nodes": scene["nodes"],
        "animations": scene["animations"], "materials": materials, "meshes": scene["meshes"],
        "textures": donor["textures"], "images": donor["images"], "accessors": scene["accessors"],
        "bufferViews": scene["bufferViews"], "samplers": donor["samplers"], "buffers": scene["buffers"],
    }
    return encode(document, result, ensure_ascii=True), {
        "texturedMeshes": meshes,
        "animationChannels": sum(len(clip["channels"]) for clip in scene["animations"]),
    }

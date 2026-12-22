"""Container boundaries shared by asset recipes; no geometry or anatomy claim."""
import struct
import unittest

from med_assets.glb import buffer_view_bytes, decode, encode, pack_buffer_view
from med_assets.glb import accessor_view, decode_single_buffer
from med_assets.glb_material import present


def container(json_bytes=b'{}  ', binary=b'abcd', *, kinds=(0x4E4F534A, 0x004E4942)):
    body = (struct.pack('<II', len(json_bytes), kinds[0]) + json_bytes
            + struct.pack('<II', len(binary), kinds[1]) + binary)
    return struct.pack('<4sII', b'glTF', 2, 12 + len(body)) + body


class GLBTests(unittest.TestCase):
    def test_read_independent_container_and_empty_binary(self):
        self.assertEqual(decode(container()), ({}, b'abcd'))
        self.assertEqual(decode(container(binary=b'')), ({}, b''))

    def test_utf8_roundtrip_preserves_binary_and_document(self):
        document = {'name': '眼 · ovary', 'extras': {'purpose': 'fixture'}}
        binary = bytearray(b'\xff\x00\x12\x80')
        raw = encode(document, binary)
        self.assertIn('眼'.encode(), raw)
        self.assertEqual(decode(raw), (document, bytes(binary)))
        self.assertEqual(binary, bytearray(b'\xff\x00\x12\x80'))
        self.assertEqual(encode(*decode(raw)), raw)

    def test_encoding_matches_fixed_container(self):
        self.assertEqual(encode({}, b'abcd'), container())
        self.assertEqual(encode({}, b''), container(binary=b''))

    def test_padding_is_explicit_and_does_not_modify_input(self):
        payload = bytearray(b'abc')
        self.assertEqual(decode(encode({}, payload)), ({}, b'abc\0'))
        self.assertEqual(payload, b'abc')
        with self.assertRaisesRegex(ValueError, 'Unaligned buffer'):
            encode({}, payload, pad_binary=False)
        self.assertEqual(encode({}, b'abcd', pad_binary=False), container())

    def test_rejects_every_truncation_and_wrong_declared_length(self):
        raw = container()
        for length in range(len(raw)):
            with self.subTest(length=length), self.assertRaises(ValueError):
                decode(raw[:length])
        for length in (0, len(raw) - 1, len(raw) + 1, 0xFFFFFFFF):
            bad = raw[:8] + struct.pack('<I', length) + raw[12:]
            with self.subTest(declared=length), self.assertRaises(ValueError):
                decode(bad)

    def test_rejects_chunk_order_types_alignment_and_trailing_data(self):
        for raw in (
            container(kinds=(0x004E4942, 0x4E4F534A)),
            container(kinds=(0x4E4F534A, 0x4E4F534A)),
            container(kinds=(0x4E4F534A, 7)),
            container(json_bytes=b'{} '),
            container(binary=b'abc'),
            container() + b'extra',
        ):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                decode(raw)
        raw = container() + struct.pack('<II', 0, 7)
        raw = raw[:8] + struct.pack('<I', len(raw)) + raw[12:]
        with self.assertRaises(ValueError):
            decode(raw)

    def test_rejects_out_of_bounds_chunk_sizes_before_unpacking(self):
        raw = container()
        for offset in (12, 24):
            bad = raw[:offset] + struct.pack('<I', 0xFFFFFFFC) + raw[offset + 4:]
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                decode(bad)

    def test_rejects_invalid_utf8_json_and_nonobject_json(self):
        for text in (b'\xff\xff\xff\xff', b'nope', b'[]  ', b'null', b'"a" ', b''):
            with self.subTest(text=text), self.assertRaises(ValueError):
                decode(container(json_bytes=text))
        with self.assertRaises(ValueError):
            encode([], b'')

    def test_rejects_wrong_header_and_lfs_pointer(self):
        raw = container()
        for value in (b'version https://git-lfs.github.com/spec/v1\n', b'',
                      b'nope' + raw[4:], raw[:4] + struct.pack('<I', 1) + raw[8:]):
            with self.subTest(value=value), self.assertRaises(ValueError):
                decode(value)

    def test_single_buffer_reader_requires_the_exact_embedded_size(self):
        document = {'buffers': [{'uri': 'source.bin', 'byteLength': 4}]}
        self.assertEqual(decode(encode(document, b'')), (document, b''))
        with self.assertRaisesRegex(ValueError, 'Expected one embedded buffer'):
            decode_single_buffer(encode(document, b'abcd'))
        document['buffers'] = [{'byteLength': 4}]
        self.assertEqual(decode_single_buffer(encode(document, b'abcd')), (document, b'abcd'))
        with self.assertRaisesRegex(ValueError, 'Expected one embedded buffer'):
            decode_single_buffer(encode(document, b''))

    def test_preserves_view_metadata_while_packing_at_aligned_offsets(self):
        source = {'buffer': 0, 'byteLength': 3, 'byteOffset': 1, 'name': 'original'}
        packed = bytearray(b'abc')
        view = pack_buffer_view(packed, source, buffer_view_bytes(b'1234', source))
        self.assertEqual(source['byteOffset'], 1)
        self.assertEqual(view, {**source, 'byteOffset': 4})
        self.assertEqual(packed, b'abc\x00234')
        self.assertEqual(buffer_view_bytes(packed, view), b'234')

    def test_rejects_external_and_out_of_bounds_buffer_views(self):
        valid = {'buffer': 0, 'byteLength': 2}
        for changed in ({'buffer': 1}, {'byteOffset': -1}, {'byteOffset': 3}, {'byteLength': -1}):
            with self.subTest(changed=changed), self.assertRaisesRegex(ValueError, 'Invalid embedded buffer view'):
                buffer_view_bytes(b'1234', {**valid, **changed})
        with self.assertRaisesRegex(ValueError, 'Empty accessor buffer view'):
            accessor_view({'accessors': [{'bufferView': 0}], 'bufferViews': [{'buffer': 0, 'byteLength': 0}]},
                          b'1234', 0)


class MaterialPresentationTests(unittest.TestCase):
    def setUp(self):
        self.scene = {
            "asset": {"version": "2.0"}, "scene": 0, "scenes": [], "nodes": [],
            "animations": [{"channels": [{"sampler": 0}]}],
            "materials": [{"name": "Original"}],
            "meshes": [{"name": name, "primitives": [{
                "attributes": {"TEXCOORD_1": 0}, "indices": 1, "material": 0,
            }]} for name in ("Wall", "Valve")],
            "accessors": [{"bufferView": i} for i in range(3)],
            "bufferViews": [{"buffer": 0, "byteOffset": i * 4, "byteLength": 4} for i in range(3)],
            "buffers": [{"byteLength": 12}],
        }
        self.donor = {
            "extensionsUsed": [], "textures": [{"source": i} for i in range(3)], "samplers": [],
            "materials": [{"name": "Baked", "normalTexture": {"index": 0}, "pbrMetallicRoughness": {
                "baseColorTexture": {"index": 1}, "metallicRoughnessTexture": {"index": 2}}}],
            "images": [{"bufferView": i} for i in range(3)],
            "bufferViews": [{"buffer": 0, "byteOffset": i * 4, "byteLength": 3} for i in range(3)],
            "buffers": [{"byteLength": 12}],
        }

    def present(self, target="Wall", uv=1):
        return present(encode(self.scene, b"UVs IndxPose"), encode(self.donor, b"norXrgbXpbrX"),
                       meshes=[target], tex_coord=uv)

    def test_maps_only_change_named_surfaces_and_leave_motion_bytes_intact(self):
        output, measurements = self.present()
        result, binary = decode_single_buffer(output)
        self.assertEqual(binary, b"UVs Indxnor\0rgb\0pbr\0Pose")
        self.assertEqual(result["animations"], self.scene["animations"])
        self.assertEqual(measurements["animationChannels"], 1)
        self.assertEqual(accessor_view(result, binary, 2)[-1], b"Pose")
        self.assertEqual([image["bufferView"] for image in result["images"]], [2, 3, 4])
        self.assertEqual(result["materials"][0]["normalTexture"]["texCoord"], 1)
        self.assertEqual(result["materials"][1], self.scene["materials"][0])
        self.assertEqual([m["primitives"][0]["material"] for m in result["meshes"]], [0, 1])

    def test_rejects_unmatched_surfaces_missing_uvs_and_external_maps(self):
        with self.assertRaisesRegex(ValueError, "Missing material targets"):
            self.present(target="Missing")
        with self.assertRaisesRegex(ValueError, "UV set missing"):
            self.present(uv=2)
        self.donor["images"][0] = {"uri": "external.png"}
        with self.assertRaisesRegex(ValueError, "embedded image"):
            self.present()

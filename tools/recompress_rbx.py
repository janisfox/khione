#!/usr/bin/env python3
"""Rewrites a binary Roblox file (.rbxl/.rbxm) with its chunks compressed
another way, to make test fixtures for the importer's decompressors.

    pip install lz4 zstandard
    python3 tools/recompress_rbx.py zstd fixtures/rbx/baseplate.rbxl fixtures/rbx/baseplate-zstd.rbxl
    python3 tools/recompress_rbx.py raw  fixtures/rbx/baseplate.rbxl out.rbxl

Roblox's own servers deliver zstd-compressed chunks; Studio writes LZ4.
"""
import struct
import sys

import lz4.block
import zstandard


def chunks(data):
    pos = 32
    while pos < len(data):
        name = data[pos:pos + 4]
        compressed, length, reserved = struct.unpack("<III", data[pos + 4:pos + 16])
        pos += 16
        stored = compressed or length
        body = data[pos:pos + stored]
        pos += stored
        if compressed:
            if body[:4] == b"\x28\xb5\x2f\xfd":
                body = zstandard.ZstdDecompressor().decompress(body, max_output_size=length)
            else:
                body = lz4.block.decompress(body, uncompressed_size=length)
        yield name, body
        if name == b"END\0":
            break


def main():
    mode, source, target = sys.argv[1:4]
    data = open(source, "rb").read()
    out = bytearray(data[:32])
    for name, body in chunks(data):
        if name == b"END\0" or mode == "raw":
            out += name + struct.pack("<III", 0, len(body), 0) + body
        elif mode == "zstd":
            packed = zstandard.ZstdCompressor(level=19).compress(body)
            out += name + struct.pack("<III", len(packed), len(body), 0) + packed
        else:
            packed = lz4.block.compress(body, store_size=False)
            out += name + struct.pack("<III", len(packed), len(body), 0) + packed
    open(target, "wb").write(out)


if __name__ == "__main__":
    main()

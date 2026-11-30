"""Worked example for the struct module (step 2.2). A scratch demo, not part of your build.

Run it from sysdesign/:   python3 -m m2.demo_struct
Read each printed line next to the line of code that produced it; the expected output is in the comments.
"""
import struct


# A different job from framing: pack a point (x, y), two unsigned 16-bit integers, into 4 bytes.
def pack_point(x, y):
    return struct.pack(">HH", x, y)   # ">" = big-endian ("network order"); "H" = unsigned 16-bit integer, one letter per value


def unpack_point(data):
    x, y = struct.unpack(">HH", data)  # unpack ALWAYS returns a tuple, here (x, y)
    return x, y


raw = pack_point(258, 3)
print(raw)                 # b'\x01\x02\x00\x03'   (\x01 is how Python shows the byte whose value is 1: two hex digits)
print(raw.hex())           # 01020003              the same four bytes written as hex digits, two per byte
print(len(raw))            # 4
print(unpack_point(raw))   # (258, 3)

# Byte order: one number, two ways to lay out its bytes.
print(struct.pack(">H", 258))  # b'\x01\x02'   big-endian: most significant byte first, like writing "258" hundreds first
print(struct.pack("<H", 258))  # b'\x02\x01'   little-endian: least significant byte first

# A single value still comes back inside a tuple.
print(struct.unpack(">I", b"\x00\x00\x01\x02"))   # (258,)
(n,) = struct.unpack(">I", b"\x00\x00\x01\x02")    # "(n,) =" takes the one value out of the tuple
print(n)                                           # 258

# The same job without struct (4 bytes, big-endian).
print((258).to_bytes(4, "big"))                    # b'\x00\x00\x01\x02'
print(int.from_bytes(b"\x00\x00\x01\x02", "big"))  # 258

# Slicing bytes: data[:4] is the first four bytes, data[4:] is everything after them.
data = b"\x00\x00\x00\x03abcXYZ"
print(data[:4], data[4:])  # b'\x00\x00\x00\x03' b'abcXYZ'

# The two errors you will meet.
for label, call in [
    ("wrong length", lambda: struct.unpack(">I", b"\x00\x01")),   # needs exactly 4 bytes
    ("number too big", lambda: struct.pack(">I", 2 ** 32)),       # the largest 4-byte unsigned value is 2**32 - 1
]:
    try:
        call()
    except struct.error as e:
        print(label, "->", type(e).__name__ + ":", e)
# wrong length -> error: unpack requires a buffer of 4 bytes
# number too big -> error: 'I' format requires 0 <= number <= 4294967295

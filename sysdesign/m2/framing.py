import struct, socket

def send_msg(sock: socket.socket, payload: bytes):
    payload_length = len(payload)
    header = struct.pack(">I", payload_length)
    sock.sendall(header)
    sock.sendall(payload)

def recv_exact(sock: socket.socket, n: int) -> bytes:
    if n==0:
        return b""
    full_msg = b""
    while True:
        if len(full_msg) == n:
            break
        msg = sock.recv(n - len(full_msg))
        if msg == b"":
            raise ConnectionError
        full_msg += msg
    return full_msg

def recv_msg(sock: socket.socket, max_size: int = 1_048_576) -> bytes:
    header = recv_exact(sock, 4)
    header = struct.unpack(">I", header)[0]
    if header > max_size:
        raise ValueError
    return recv_exact(sock, header)

if __name__ == "__main__":
    """Self-check for step 2.2 (framing). A tutor-supplied tool, not part of your build.

    Run it from the sysdesign/ folder:   python3 -m m2.selfcheck_2_2
    It tests send_msg, recv_exact and recv_msg from m2/framing.py over socket.socketpair(), so no server or port is needed.
    Every check prints PASS or FAIL with a one-line reason. Fix the first FAIL first: later ones often follow from it.
    """
    import os
    import socket
    import struct
    import threading
    import time

    # from m2.framing import send_msg, recv_msg, recv_exact

    results = []
    threading.excepthook = lambda args: None  # a failed sender thread (peer already gone) must not bury the PASS/FAIL lines in tracebacks


    def pair():
        a, b = socket.socketpair()
        b.settimeout(3)  # a receive that waits too long raises TimeoutError instead of hanging this script
        return a, b


    def check(name, fn):
        try:
            ok, detail = fn()
        except Exception as e:
            ok, detail = False, f"{type(e).__name__}: {e}"
        results.append(ok)
        print(("PASS  " if ok else "FAIL  ") + name + (" - " + detail if detail else ""))


    def frame(payload):
        return struct.pack(">I", len(payload)) + payload


    def drip(sock, data, gap=0.01, step=1):
        def run():
            for i in range(0, len(data), step):
                sock.sendall(data[i:i + step])
                time.sleep(gap)
        threading.Thread(target=run, daemon=True).start()


    def raises(exc, fn):
        try:
            v = fn()
        except exc as e:
            return True, f"raised {type(e).__name__}"
        except Exception as e:
            return False, f"raised {type(e).__name__} ({e}), expected {exc.__name__}"
        return False, f"returned {v!r}, expected {exc.__name__}"


    def wire_format():
        a, b = pair()
        send_msg(a, b"hi")
        raw = recv_exact_plain(b, 6)
        return raw == b"\x00\x00\x00\x02hi", f"bytes on the wire: {raw!r}"


    def recv_exact_plain(sock, n):
        data = b""
        while len(data) < n:
            chunk = sock.recv(n - len(data))
            if not chunk:
                break
            data += chunk
        return data


    def round_trip():
        a, b = pair()
        send_msg(a, b"hello world")
        got = recv_msg(b)
        return got == b"hello world", f"got {got!r}"


    def empty_message():
        a, b = pair()
        send_msg(a, b"")
        got = recv_msg(b)
        return got == b"", f"got {got!r}"


    def two_in_one_burst():
        a, b = pair()
        a.sendall(frame(b"abc") + frame(b"hi"))  # both messages leave in a single send
        first, second = recv_msg(b), recv_msg(b)
        return (first, second) == (b"abc", b"hi"), f"got {first!r} then {second!r}"


    def one_byte_at_a_time():
        a, b = pair()
        drip(a, frame(b"hello world"))
        got = recv_msg(b)
        return got == b"hello world", f"got {got!r}"


    def header_split():
        a, b = pair()
        data = frame(b"split header")

        def run():
            a.sendall(data[:2])
            time.sleep(0.2)
            a.sendall(data[2:])
        threading.Thread(target=run, daemon=True).start()
        got = recv_msg(b)
        return got == b"split header", f"got {got!r}"


    def large_message():
        a, b = pair()
        b.settimeout(10)
        data = os.urandom(500_000)
        threading.Thread(target=lambda: send_msg(a, data), daemon=True).start()
        got = recv_msg(b, max_size=1_000_000)
        return got == data, f"{len(got)} of {len(data)} bytes"


    def claims_four_gigabytes():
        a, b = pair()
        b.settimeout(2)
        a.sendall(struct.pack(">I", 4_000_000_000))  # only the header, no body will ever follow
        return raises(ValueError, lambda: recv_msg(b))


    def size_limit_edges():
        a, b = pair()
        a.sendall(frame(b"x" * 1000))
        ok_part = recv_msg(b, max_size=1000) == b"x" * 1000
        a.sendall(struct.pack(">I", 1001))
        ok, detail = raises(ValueError, lambda: recv_msg(b, max_size=1000))
        return ok_part and ok, f"exactly max_size accepted: {ok_part}; max_size + 1: {detail}"


    def close_inside_header():
        a, b = pair()
        a.sendall(b"\x00\x00")
        a.close()
        return raises(ConnectionError, lambda: recv_msg(b))


    def close_inside_body():
        a, b = pair()
        a.sendall(struct.pack(">I", 10) + b"abcd")
        a.close()
        return raises(ConnectionError, lambda: recv_msg(b))


    def close_before_anything():
        a, b = pair()
        a.close()
        return raises(ConnectionError, lambda: recv_msg(b))


    def recv_exact_pieces():
        a, b = pair()
        drip(a, b"0123456789", gap=0.02, step=3)
        got = recv_exact(b, 10)
        return got == b"0123456789", f"got {got!r}"


    def recv_exact_zero_and_no_overread():
        a, b = pair()
        if recv_exact(b, 0) != b"":
            return False, "recv_exact(sock, 0) should return b'' at once"
        a.sendall(b"ABCDEFGHIJKL")
        first = recv_exact(b, 10)
        rest = recv_exact(b, 2)
        return (first, rest) == (b"ABCDEFGHIJ", b"KL"), f"first {first!r}, then {rest!r} (nothing may be lost between calls)"


    def no_overread_after_partial():
        a, b = pair()

        def run():
            a.sendall(b"ABCD")
            time.sleep(0.2)
            a.sendall(b"EFGHIJKL")  # the last two bytes belong to the NEXT read
        threading.Thread(target=run, daemon=True).start()
        first = recv_exact(b, 10)
        rest = recv_exact(b, 2)
        return (first, rest) == (b"ABCDEFGHIJ", b"KL"), f"first {first!r}, then {rest!r} (a read must ask only for what is still missing)"


    check("wire format: 4-byte big-endian length, then the payload", wire_format)
    check("round trip of one message", round_trip)
    check("empty message", empty_message)
    check("two messages sent in one burst come out separately", two_in_one_burst)
    check("message arrives one byte at a time", one_byte_at_a_time)
    check("header arrives in two pieces", header_split)
    check("500,000-byte message", large_message)
    check("header claims 4,000,000,000 bytes -> ValueError, without waiting for a body", claims_four_gigabytes)
    check("size limit: max_size accepted, max_size + 1 rejected", size_limit_edges)
    check("peer closes inside the header -> ConnectionError", close_inside_header)
    check("peer closes inside the body -> ConnectionError", close_inside_body)
    check("peer closes before any byte -> ConnectionError", close_before_anything)
    check("recv_exact collects pieces", recv_exact_pieces)
    check("recv_exact(0) and no over-read", recv_exact_zero_and_no_overread)
    check("no over-read when the bytes arrive in two parts", no_overread_after_partial)
    print(f"\n{sum(results)} of {len(results)} checks passed")
    os._exit(0)
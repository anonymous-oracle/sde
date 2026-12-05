import socket

DGRAM_SIZE = 65535

def serve(host: str, port: int):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind((host, port))
        while True:
            data, addr = s.recvfrom(DGRAM_SIZE)
            s.sendto(data, addr)

def send_once(host: str, port: int, payload: bytes, timeout: float = 1.0) -> bytes:
    # try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
            client.settimeout(timeout)
            client.sendto(payload,(host, port))
            return client.recvfrom(DGRAM_SIZE)[0]
    # except TimeoutError as err:
    #     print(err)
    #     return b""

if __name__ == "__main__":
    """Self-check for step 2.4 (UDP echo). A tutor-supplied tool, not part of your build.

    Run it from the sysdesign/ folder:   python3 -m m2.selfcheck_2_4
    It starts your serve() in a background thread on a free local port and talks to it with send_once() and with a raw
    socket of its own. Every check prints PASS or FAIL with a one-line reason; fix the first FAIL first.
    """
    import os
    import socket
    import threading
    import time


    HOST = "127.0.0.1"
    results = []
    threading.excepthook = lambda args: None


    def free_port():
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.bind((HOST, 0))
            return s.getsockname()[1]


    PORT = free_port()
    threading.Thread(target=serve, args=(HOST, PORT), daemon=True).start()
    time.sleep(0.5)


    def check(name, fn):
        out = {}

        def run():
            try:
                out["r"] = fn()
            except Exception as e:
                out["r"] = (False, f"{type(e).__name__}: {e}")
        t = threading.Thread(target=run, daemon=True)
        t.start()
        t.join(8)  # a check that waits for ever (for example a receive with no timeout) is reported as a FAIL, not a frozen script
        ok, detail = out.get("r", (False, "hung: nothing came back within 8 s (is there a timeout? did the server stop?)"))
        results.append(ok)
        print(("PASS  " if ok else "FAIL  ") + name + (" - " + detail if detail else ""))


    def raw_client():
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(2)
        return s


    def simple_echo():
        got = send_once(HOST, PORT, b"hello")
        return got == b"hello", f"got {got!r}"


    def returns_bytes():
        got = send_once(HOST, PORT, b"x")
        return type(got) is bytes, f"type {type(got).__name__}"


    def empty_datagram():
        got = send_once(HOST, PORT, b"")
        return got == b"", f"got {got!r} (an empty datagram is a real message, not a hang-up)"


    def all_byte_values():
        data = bytes(range(256))
        got = send_once(HOST, PORT, data)
        return got == data, f"{len(got)} of {len(data)} bytes, equal: {got == data}"


    def large_datagram():
        data = os.urandom(8000)
        got = send_once(HOST, PORT, data)
        return got == data, f"{len(got)} of {len(data)} bytes (a receive buffer that is too small cuts the rest off silently)"


    def boundaries_kept():
        c = raw_client()
        c.sendto(b"abc", (HOST, PORT))
        c.sendto(b"defg", (HOST, PORT))
        first = c.recvfrom(65535)[0]
        second = c.recvfrom(65535)[0]
        c.close()
        return (first, second) == (b"abc", b"defg"), f"got {first!r} then {second!r}"


    def many_in_a_row():
        for i in range(200):
            msg = f"msg-{i}".encode()
            if send_once(HOST, PORT, msg) != msg:
                return False, f"message {i} came back wrong"
        return True, "200 round trips"


    def interleaved_clients():
        a, b = raw_client(), raw_client()
        a.sendto(b"from-a", (HOST, PORT))
        b.sendto(b"from-b", (HOST, PORT))
        ra, rb = a.recvfrom(65535)[0], b.recvfrom(65535)[0]
        a.close(), b.close()
        return (ra, rb) == (b"from-a", b"from-b"), f"a got {ra!r}, b got {rb!r} (each reply goes back to its own sender)"


    def burst_of_100():
        c = raw_client()
        for i in range(100):
            c.sendto(f"{i}".encode(), (HOST, PORT))
        got = set()
        try:
            while len(got) < 100:
                got.add(c.recvfrom(65535)[0])
        except TimeoutError:
            pass
        c.close()
        return len(got) == 100, f"{len(got)} of 100 replies (loopback should lose nothing here)"


    def nobody_home():
        dead = free_port()
        t0 = time.time()
        try:
            send_once(HOST, dead, b"anyone?", timeout=0.5)
        except TimeoutError:
            dt = time.time() - t0
            return 0.4 <= dt <= 1.5, f"TimeoutError after {dt:.2f} s (asked for 0.5 s)"
        return False, "returned instead of raising TimeoutError"


    def timeout_is_respected():
        dead = free_port()
        t0 = time.time()
        try:
            send_once(HOST, dead, b"x", timeout=0.2)
        except TimeoutError:
            dt = time.time() - t0
            return dt < 0.6, f"TimeoutError after {dt:.2f} s (asked for 0.2 s)"
        return False, "returned instead of raising TimeoutError"


    def still_serving_after_failures():
        got = send_once(HOST, PORT, b"alive?")
        return got == b"alive?", f"got {got!r}"


    check("simple echo", simple_echo)
    check("send_once returns bytes", returns_bytes)
    check("empty datagram comes back as b''", empty_datagram)
    check("all 256 byte values", all_byte_values)
    check("8,000-byte datagram", large_datagram)
    check("two sends -> two separate replies", boundaries_kept)
    check("200 round trips in a row", many_in_a_row)
    check("two clients, each gets its own reply", interleaved_clients)
    check("burst of 100 datagrams", burst_of_100)
    check("no server: TimeoutError after about the timeout asked for", nobody_home)
    check("a short timeout (0.2 s) is respected", timeout_is_respected)
    check("server still alive after all of the above", still_serving_after_failures)
    print(f"\n{sum(results)} of {len(results)} checks passed")
    os._exit(0)

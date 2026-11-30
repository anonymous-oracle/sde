import socket

def serve(host: str, port: int):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((host, port))
        s.listen()
        while True:
            try:
                conn, addr = s.accept()
                while True:
                    data = conn.recv(65536)
                    if not data:
                        conn.close()
                        break
                    conn.sendall(data)
            except Exception as err:
                conn.close()
                print(err)


def echo(host: str, port: int, payload: bytes):
    payload_length = len(payload)
    with socket.create_connection((host, port)) as c:
        c.sendall(payload)
        echo_result = b""
        while True:
            if len(echo_result) == payload_length:
                break
            echo = c.recv(65536)
            if echo == b"":
                c.close()
                raise ConnectionError
            echo_result += echo
    # if payload != echo_payload:
    #     raise ConnectionError()
    return echo_result


if __name__ == "__main__":
    """Self-check for step 2.1 (TCP echo). A tutor-supplied tool, not part of your build.

    Run it from the sysdesign/ folder:   python3 -m m2.selfcheck_2_1
    It starts your serve() in a background thread and tests serve() and echo() from m2/tcp_echo.py.
    Every check prints PASS or FAIL with a one-line reason. Fix the first FAIL first: later ones often follow from it.
    """
    import os
    import socket
    import struct
    import threading
    import time

    # from m2.tcp_echo import serve, echo

    HOST = "127.0.0.1"
    state = {"port": None, "thread": None, "restarts": 0}
    server_errors = []
    results = []


    def _remember(args):
        # when the server thread dies, keep the reason instead of only printing a traceback
        server_errors.append(f"{args.exc_type.__name__}: {args.exc_value}")


    threading.excepthook = _remember


    def free_port():
        s = socket.socket()
        s.bind((HOST, 0))
        port = s.getsockname()[1]
        s.close()
        return port


    def start_server():
        state["port"] = free_port()
        state["thread"] = threading.Thread(target=serve, args=(HOST, state["port"]), daemon=True)
        state["thread"].start()
        time.sleep(0.5)


    def ensure_server():
        # a crashed server is restarted so that each check reports on its own
        if not state["thread"].is_alive():
            state["restarts"] += 1
            start_server()


    def read_exact(conn, n, timeout=3.0):
        conn.settimeout(timeout)
        data = b""
        while len(data) < n:
            chunk = conn.recv(65536)
            if chunk == b"":
                break
            data += chunk
        return data


    def check(name, fn):
        ensure_server()
        before = len(server_errors)
        try:
            ok, detail = fn()
        except Exception as e:
            ok, detail = False, f"{type(e).__name__}: {e}"
        if len(server_errors) > before:
            detail += f"  [your server stopped with {server_errors[-1]}]"
        results.append(ok)
        print(("PASS  " if ok else "FAIL  ") + name + (" - " + detail if detail else ""))


    def call_with_timeout(fn, seconds=5):
        box = {}

        def run():
            try:
                box["value"] = fn()
            except BaseException as e:
                box["error"] = e

        t = threading.Thread(target=run, daemon=True)
        t.start()
        t.join(seconds)
        if t.is_alive():
            return "hung", None
        if "error" in box:
            return "raised", box["error"]
        return "ok", box["value"]


    # ---- checks on your serve(), using plain sockets as the client ----

    def one_message():
        with socket.create_connection((HOST, state["port"]), timeout=3) as c:
            c.sendall(b"hello")
            got = read_exact(c, 5)
        return got == b"hello", f"got {got!r}"


    def several_messages():
        got = []
        with socket.create_connection((HOST, state["port"]), timeout=3) as c:
            for m in (b"one", b"two", b"three"):
                c.sendall(m)
                got.append(read_exact(c, len(m)))
        return got == [b"one", b"two", b"three"], f"got {got!r}"


    def one_byte_at_a_time():
        msg = b"ABCDEFGHIJ"
        with socket.create_connection((HOST, state["port"]), timeout=3) as c:
            for i in range(len(msg)):
                c.sendall(msg[i:i + 1])
                time.sleep(0.02)
            got = read_exact(c, len(msg))
        return got == msg, f"got {got!r}"


    def one_megabyte():
        data = os.urandom(1_000_000)
        with socket.create_connection((HOST, state["port"]), timeout=10) as c:
            threading.Thread(target=lambda: c.sendall(data), daemon=True).start()
            got = read_exact(c, len(data), timeout=5)
        return got == data, f"{len(got)} of {len(data)} bytes came back"


    def all_byte_values():
        data = bytes(range(256)) * 4
        with socket.create_connection((HOST, state["port"]), timeout=3) as c:
            c.sendall(data)
            got = read_exact(c, len(data))
        return got == data, f"{len(got)} of {len(data)} bytes came back"


    def next_client_served(label):
        with socket.create_connection((HOST, state["port"]), timeout=3) as c:
            c.sendall(b"next")
            got = read_exact(c, 4)
        return got == b"next", f"{label}; the next client got {got!r}"


    def silent_hangup():
        socket.create_connection((HOST, state["port"]), timeout=3).close()  # connects, sends nothing, hangs up
        time.sleep(0.3)
        return next_client_served("after a silent hang-up")


    def client_reset():
        c = socket.create_connection((HOST, state["port"]), timeout=3)
        c.sendall(b"0123456789")
        c.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        c.close()  # closing with linger 0 makes the OS send a reset instead of a polite close
        time.sleep(0.3)
        return next_client_served("after a reset")


    def two_clients_in_turn():
        got = []
        for m in (b"first", b"second"):
            with socket.create_connection((HOST, state["port"]), timeout=3) as c:
                c.sendall(m)
                got.append(read_exact(c, len(m)))
        return got == [b"first", b"second"], f"got {got!r}"


    # ---- checks on your echo(), against your own serve() ----

    def echo_check(payload):
        def run():
            status, value = call_with_timeout(lambda: echo(HOST, state["port"], payload))
            if status == "hung":
                return False, "no answer after 5 s"
            if status == "raised":
                return False, f"raised {type(value).__name__}: {value}"
            return (type(value) is bytes and value == payload), f"returned {type(value).__name__} of length {len(value)}"
        return run


    def early_close():
        lsock = socket.socket()
        lsock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        lsock.bind((HOST, 0))
        lsock.listen()
        port = lsock.getsockname()[1]

        def short_server():
            conn, _ = lsock.accept()
            got = b""
            while len(got) < 10:  # read the whole payload first, so the hang-up below is a normal close
                got += conn.recv(100)
            conn.sendall(b"abc")  # echoes only 3 of the 10 bytes, then hangs up normally
            conn.close()

        threading.Thread(target=short_server, daemon=True).start()
        status, value = call_with_timeout(lambda: echo(HOST, port, b"abcdefghij"))
        if status == "hung":
            return False, "no answer after 5 s"
        if status == "raised":
            return isinstance(value, ConnectionError), f"raised {type(value).__name__}"
        return False, f"returned {value!r} instead of raising ConnectionError"


    start_server()
    print("serve() checks")
    check("one short message", one_message)
    check("several messages on one connection", several_messages)
    check("peer sends one byte at a time", one_byte_at_a_time)
    check("1 MB stream", one_megabyte)
    check("all 256 byte values", all_byte_values)
    check("client connects, sends nothing, hangs up", silent_hangup)
    check("client vanishes abruptly (reset)", client_reset)
    check("two clients, one after the other", two_clients_in_turn)
    print("echo() checks (against your serve())")
    check("short payload", echo_check(b"hello"))
    check("empty payload returns b''", echo_check(b""))
    check("20,000 bytes", echo_check(b"x" * 20000))
    check("32,768 bytes (the stated maximum)", echo_check(bytes(range(256)) * 128))
    check("server closes before the whole payload came back -> ConnectionError", early_close)
    print(f"\n{sum(results)} of {len(results)} checks passed")
    if state["restarts"]:
        print(f"(your server stopped and was restarted {state['restarts']} time(s) during the checks)")
    os._exit(0)

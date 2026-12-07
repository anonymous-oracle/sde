import random, socket

DGRAM_SIZE = 65535

def send_copies(listener: socket.socket, packet: bytes, receiver_addr: str, receiver_port: int, copies: int = 1):
    for _ in range(copies):
        listener.sendto(packet, (receiver_addr, receiver_port))        


def run_proxy(listen_port: int, server_host: str, server_port: int, drop: float = 0.0, dup: float = 0.0, reorder: float = 0.0, seed: int | None = None) -> None:
    rng = random.Random(seed)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as listener:
        listener.bind(("127.0.0.1", listen_port))
        recent_addr, recent_port = None, None
        slot = None
        while True:
            packet, addr = listener.recvfrom(DGRAM_SIZE)
            if addr != (server_host, server_port) and recent_addr is None:
                recent_addr, recent_port = addr[0], addr[1]
            copies = 1
            if rng.random() < drop:
                continue
            if rng.random() < dup:
                copies = 2
            if slot is None:
                if rng.random() < reorder:
                    if addr == (server_host, server_port):
                        slot = (packet, (recent_addr, recent_port), copies)
                    elif addr == (recent_addr, recent_port):
                        slot = (packet, (server_host, server_port), copies)
                    copies = 1
                    continue
            else:
                if slot is not None:
                    packet, addr, copies = slot[0], slot[1], slot[2]
                    slot = None
                send_copies(listener, packet, addr[0], addr[1], copies)
                continue
            if addr == (server_host, server_port):
                if recent_addr is not None:
                    send_copies(listener, packet, recent_addr, recent_port, copies)
                else:
                    recent_addr, recent_port = addr[0], addr[1]
            elif addr == (recent_addr, recent_port):
                send_copies(listener, packet, server_host, server_port, copies)
            else:
                send_copies(listener, packet, server_host, server_port, copies)
                recent_addr, recent_port = addr[0], addr[1]
        

if __name__ == "__main__":
    """Self-check for step 2.4b (the lossy wrapper). A tutor-supplied tool, not part of your build.

    Run it from the sysdesign/ folder:   python3 -m m2.selfcheck_2_4b
    It starts your run_proxy() in background threads on free local ports, sends numbered datagrams through it to a small
    receiver of its own, and counts what arrives. Because loss is random, the checks use ranges that a correct proxy
    stays inside almost every time (more than 4 standard deviations of room); if one range check fails, run it once more
    before suspecting your code, but a FAIL that repeats is real.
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


    def start_proxy(server_port, **kw):
        lp = free_port()
        threading.Thread(target=run_proxy, args=(lp, HOST, server_port), kwargs=kw, daemon=True).start()
        time.sleep(0.3)
        return lp


    def sink():
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind((HOST, 0))
        s.settimeout(0.5)
        return s, s.getsockname()[1]


    def sender():
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(1)
        return s


    def check(name, fn):
        out = {}

        def run():
            try:
                out["r"] = fn()
            except Exception as e:
                out["r"] = (False, f"{type(e).__name__}: {e}")
        t = threading.Thread(target=run, daemon=True)
        t.start()
        t.join(40)
        ok, detail = out.get("r", (False, "hung: no result within 40 s (a loop that never ends, or a crash that stopped the proxy?)"))
        results.append(ok)
        print(("PASS  " if ok else "FAIL  ") + name + (" - " + detail if detail else ""))


    def drain(sock):
        got = []
        try:
            while True:
                got.append(sock.recvfrom(65535)[0])
        except TimeoutError:
            pass
        return got


    def push(n, **kw):
        """Send n numbered datagrams through a proxy to a sink; return what the sink received, in arrival order."""
        k, kp = sink()
        lp = start_proxy(kp, **kw)
        c = sender()
        got = []
        done = threading.Event()

        def collect():            # the sink reads while the sender is still sending, so its own buffer never overflows
            while not done.is_set():
                try:
                    got.append(int(k.recvfrom(65535)[0]))
                except TimeoutError:
                    pass
        t = threading.Thread(target=collect, daemon=True)
        t.start()
        for i in range(n):
            c.sendto(str(i).encode(), (HOST, lp))
            if i % 10 == 9:
                time.sleep(0.002)   # pace the sender a little so the proxy's receive buffer never overflows
        time.sleep(0.8)
        done.set()
        t.join()
        c.close()
        k.close()
        return got


    def clean_pass():
        got = push(500)
        return got == list(range(500)), f"{len(got)} arrived, in order: {got == sorted(got)}"


    def drop_30():
        n = 2000
        got = push(n, drop=0.3, seed=1)
        ok = 1300 <= len(got) <= 1500 and len(set(got)) == len(got) and got == sorted(got)
        return ok, f"{len(got)} of {n} arrived (expected about 1400, range 1300-1500), duplicates: {len(got) - len(set(got))}"


    def drop_all_and_none():
        all_gone = push(200, drop=1.0)
        return all_gone == [], f"drop=1.0: {len(all_gone)} arrived (expected 0)"


    def dup_25():
        n = 2000
        got = push(n, dup=0.25, seed=2)
        ok = 2380 <= len(got) <= 2620 and set(got) == set(range(n))
        return ok, f"{len(got)} arrived (expected about 2500, range 2380-2620), distinct: {len(set(got))} of {n}"


    def reorder_30():
        n = 2000
        got = push(n, reorder=0.3, seed=3)
        pos = {v: i for i, v in enumerate(got)}
        missing = n - len(pos)
        shifts = [pos[v] - v for v in pos]
        swaps = sum(1 for a, b in zip(got, got[1:]) if b < a)
        ok = len(got) == len(pos) and missing <= 1 and max(shifts) <= 1 and min(shifts) >= -1 and swaps >= 200
        return ok, f"{len(got)} arrived, missing {missing} (the last one may stay held), out-of-order pairs {swaps} (expected 200+), latest/earliest shift {max(shifts)}/{min(shifts)} (a held datagram is released right after the next one, so at most 1)"


    def same_seed_same_fate():
        a = push(300, drop=0.3, dup=0.1, reorder=0.1, seed=99)
        b = push(300, drop=0.3, dup=0.1, reorder=0.1, seed=99)
        c = push(300, drop=0.3, dup=0.1, reorder=0.1, seed=100)
        return a == b and a != c, f"same seed identical: {a == b}; different seed differs: {a != c} (use random.Random(seed), not the shared module-level generator)"


    def echo_server():
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind((HOST, 0))
        port = s.getsockname()[1]

        def loop():
            while True:
                d, a = s.recvfrom(65535)
                s.sendto(d, a)
        threading.Thread(target=loop, daemon=True).start()
        return port


    def return_path_clean():
        lp = start_proxy(echo_server())
        c = sender()
        for i in range(100):
            m = f"r{i}".encode()
            c.sendto(m, (HOST, lp))
            d, a = c.recvfrom(65535)
            if d != m or a[1] != lp:
                return False, f"round trip {i}: got {d!r} from port {a[1]} (expected {m!r} from the proxy's port {lp})"
        c.close()
        return True, "100 round trips; replies come from the proxy's own port"


    def return_path_drop():
        n = 800
        lp = start_proxy(echo_server(), drop=0.5, seed=5)
        c = sender()
        c.settimeout(0.03)
        got = []
        for batch in range(0, n, 20):
            for i in range(batch, batch + 20):
                c.sendto(str(i).encode(), (HOST, lp))
            got += drain(c)
        c.close()
        return 150 <= len(got) <= 250, f"{len(got)} of {n} echoes came back (drop applies on the way there and back: expected about 200, range 150-250)"


    def odd_sizes_and_stray_server_datagram():
        k, kp = sink()
        lp = start_proxy(kp)
        k.sendto(b"early reply, no client known yet", (HOST, lp))    # server-side datagram before any client has spoken
        time.sleep(0.1)
        c = sender()
        big = os.urandom(8000)
        for payload in (b"", big, b"after"):
            c.sendto(payload, (HOST, lp))
        got = drain(k)
        return got == [b"", big, b"after"], f"got {[len(x) for x in got]} bytes per datagram (expected [0, 8000, 5]); a datagram from the server before any client is simply dropped"


    def second_client_takes_over():
        port = echo_server()
        lp = start_proxy(port)
        a, b = sender(), sender()
        a.sendto(b"A1", (HOST, lp))
        ra = a.recvfrom(65535)[0]
        b.sendto(b"B1", (HOST, lp))
        rb = b.recvfrom(65535)[0]
        return (ra, rb) == (b"A1", b"B1"), f"a got {ra!r}, b got {rb!r} (replies go to the most recent client)"


    check("all probabilities 0: everything arrives once, in order", clean_pass)
    check("drop = 1.0 delivers nothing", drop_all_and_none)
    check("drop = 0.3: about 70% arrive, in order, no duplicates", drop_30)
    check("dup = 0.25: about 125% arrive, none missing", dup_25)
    check("reorder = 0.3: nothing lost, pairs swapped, each at most one place late", reorder_30)
    check("same seed gives the same fate, a different seed does not", same_seed_same_fate)
    check("replies travel back through the proxy to the client", return_path_clean)
    check("drop = 0.5 on both legs: about 25% of echoes come back", return_path_drop)
    check("empty and 8,000-byte datagrams; early server datagram does not crash it", odd_sizes_and_stray_server_datagram)
    check("a second client takes over the return path", second_client_takes_over)
    print(f"\n{sum(results)} of {len(results)} checks passed")
    os._exit(0)
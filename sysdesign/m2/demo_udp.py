"""Worked example for UDP sockets (step 2.4). A scratch demo, not part of your build.

Run it from sysdesign/:   python3 -m m2.demo_udp
The job here is different from your build: a "shout" server that replies with the text in capitals.
Read each printed line next to the code that produced it; expected output is in the comments.
"""
import socket
import threading
import time

HOST, PORT = "127.0.0.1", 50123   # if this port is busy on your machine, change it


def shout_server():
    # SOCK_DGRAM = datagram socket (UDP). There is no listen() and no accept(): a datagram socket has no connections.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind((HOST, PORT))                      # claim the port, as with TCP
        while True:
            data, addr = s.recvfrom(65535)        # waits for ONE datagram; returns (its bytes, sender's (host, port))
            s.sendto(data.upper(), addr)          # no connection to write to: every send names its destination


threading.Thread(target=shout_server, daemon=True).start()
time.sleep(0.2)                                   # give the server time to bind

client = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)   # the client needs no bind(): the first sendto picks a free port
client.settimeout(1.0)                            # recvfrom now raises TimeoutError after 1 s instead of waiting forever

print(client.sendto(b"hello", (HOST, PORT)))      # 5      sendto returns how many bytes it handed over
data, addr = client.recvfrom(65535)
print(data, addr)                                 # b'HELLO' ('127.0.0.1', 50123)   the address is where the reply CAME FROM

# 1. Message boundaries are kept (the opposite of TCP): two sends, two receives, never merged or split.
client.sendto(b"abc", (HOST, PORT))
client.sendto(b"defg", (HOST, PORT))
print(client.recvfrom(65535)[0], client.recvfrom(65535)[0])   # b'ABC' b'DEFG'

# 2. An empty datagram is a real message. b"" does NOT mean "closed" here, there is nothing to close.
client.sendto(b"", (HOST, PORT))
print(client.recvfrom(65535)[0])                  # b''

# 3. The trap: a buffer smaller than the datagram silently throws the rest away.
client.sendto(b"0123456789", (HOST, PORT))
print(client.recvfrom(4)[0])                      # b'0123'   the other 6 bytes are gone for good; no error, no warning
# A TCP recv(4) would have left the rest waiting in the stream. A datagram is delivered whole or not at all.

# 4. Nobody home: sendto still "succeeds" (UDP never checks), and only the timeout tells you nothing came back.
print(client.sendto(b"anyone?", (HOST, 50999)))   # 7      no server on port 50999
try:
    client.recvfrom(65535)
except TimeoutError as e:                         # TimeoutError is what settimeout raises (it was socket.timeout in older Pythons)
    print("timed out:", type(e).__name__)         # timed out: TimeoutError

client.close()

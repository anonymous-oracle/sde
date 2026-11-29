import socket

def serve_once(host: str, port: int):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((host, port))
        s.listen()
        conn, addr = s.accept()
        with conn:
            conn.sendall(f"Hello. {addr[0]}:{addr[1]}\n".encode())

def read_greeting(host, port):
    with socket.create_connection((host, port)) as c:
        chunks = []
        while True:
            data = c.recv(4096)
            if data == b"":
                break
            chunks.append(data)
    return b"".join(chunks)
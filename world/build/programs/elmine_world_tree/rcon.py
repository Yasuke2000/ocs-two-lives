"""minimal RCON client for the local own-world server (port 25576, password from server.properties).
python rcon.py "<command>" """
import socket, struct, sys
props = dict(l.strip().split('=', 1) for l in open('C:/ttl/own-world/server/server.properties', encoding='utf-8')
             if '=' in l and not l.startswith('#'))
s = socket.create_connection(('127.0.0.1', int(props.get('rcon.port', 25576))), timeout=30)


def pkt(i, t, body):
    b = body.encode('utf-8') + b'\x00\x00'
    s.sendall(struct.pack('<iii', len(b) + 8, i, t) + b)
    n = struct.unpack('<i', s.recv(4))[0]
    d = b''
    while len(d) < n:
        d += s.recv(n - len(d))
    return d[8:-2].decode('utf-8', 'replace')


pkt(1, 3, props['rcon.password'])
print(pkt(2, 2, sys.argv[1])[:800])

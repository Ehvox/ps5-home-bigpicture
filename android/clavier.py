import array, os, socket, struct, time
class Clavier:      # clavier virtuel de cage : touches envoyées à Android même fenêtre cachée
    def __init__(self, nom):
        self.s = s = socket.socket(socket.AF_UNIX); s.settimeout(3); s.connect(nom)
        self.m(1, 1, struct.pack('<I', 2)); self.m(1, 0, struct.pack('<I', 3)); g = {}; fds = []; buf = b''; etape = 0
        while etape < 2:
            data, anc, *_ = s.recvmsg(65536, 256); buf += data
            for l, t, c in anc: fds += array.array('i', c[:len(c) // 4 * 4])
            while len(buf) >= 8:
                o, op, n = struct.unpack('<IHH', buf[:8])
                if len(buf) < n: break
                b, buf = buf[8:n], buf[n:]
                if o == 2: l = struct.unpack('<I', b[4:8])[0]; g[b[8:7 + l].decode()] = struct.unpack('<I', b[:4])[0]
                elif o == 3:
                    for i, k in ((4, 'wl_seat'), (5, 'zwp_virtual_keyboard_manager_v1')):
                        z = k.encode() + b'\0'; self.m(2, 0, struct.pack('<II', g[k], len(z)) + z + b'\0' * (-len(z) % 4) + struct.pack('<II', 1, i))
                    self.m(4, 1, struct.pack('<I', 6))
                elif o == 6 and op == 0:
                    f, t = struct.unpack('<II', b); self.m(5, 0, struct.pack('<II', 4, 7))
                    s.sendmsg([struct.pack('<IHHII', 7, 0, 16, f, t)], [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array('i', fds[:1]))]); etape = 2
        for f in fds: os.close(f)
    def m(self, o, op, b=b''): self.s.sendall(struct.pack('<IHH', o, op, 8 + len(b)) + b)
    def touche(self, k, d=.03):
        for v in (1, 0): self.m(7, 1, struct.pack('<III', int(time.monotonic() * 1000) & 0xffffffff, k, v)); time.sleep(d)

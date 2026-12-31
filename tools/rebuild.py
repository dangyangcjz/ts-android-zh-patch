import struct, json

src = open('base_res.arsc','rb').read()
poolzh = json.load(open('poolzh.json'))
poolzh = {int(k): v for k, v in poolzh.items()}

# --- parse pool at offset 12 ---
o = 12
type_, hdr, size = struct.unpack_from('<HHI', src, o)
cnt, scnt, flags, start, stysts = struct.unpack_from('<IIIII', src, o+8)
assert type_==1 and flags & 256, (type_, hex(flags))
offs = struct.unpack_from('<%dI' % cnt, src, o+28)
base = o + start

def read_utf8(d, pp):
    a = d[pp]; pp += 2 if a & 0x80 else 1
    m = d[pp]; pp += 1
    if m & 0x80:
        m = ((m & 0x7f) << 8) | d[pp]; pp += 1
    return d[pp:pp+m], pp+m

strings = []
for x in offs:
    b, _ = read_utf8(src, base + x)
    strings.append(b.decode('utf-8'))
assert len(strings) == cnt

new_strings = [poolzh.get(i, s) for i, s in enumerate(strings)]
changed = sum(1 for i,s in enumerate(strings) if poolzh.get(i,s)!=s)
print('pool', cnt, 'changed', changed)

# --- build new pool (UTF-8) ---
def enc_len(n):
    if n <= 0x7f: return bytes([n])
    return bytes([(n >> 8) | 0x80, n & 0xff])

data = bytearray()
off_list = []
for s in new_strings:
    b = s.encode('utf-8')
    u16len = len(s.encode('utf-16-le')) // 2
    off_list.append(len(data))
    data += enc_len(u16len)
    data += enc_len(len(b))
    data += b
    data += b'\x00'

while len(data) % 4: data += b'\x00'

new_start = 28 + 4*cnt
new_size = new_start + len(data)
chunk = bytearray()
chunk += struct.pack('<HHI', 1, 28, new_size)
chunk += struct.pack('<IIIII', cnt, scnt, 0x100, new_start, 0)
chunk += b''.join(struct.pack('<I', x) for x in off_list)
chunk += data
assert len(chunk) == new_size

out = bytearray(src[:12] + chunk + src[12+size:])
struct.pack_into('<I', out, 4, len(out))  # table total size
open('new_res.arsc','wb').write(out)
print('new arsc size', len(out), 'old', len(src))

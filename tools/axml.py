import struct, zipfile, sys

def parse(path):
    d = zipfile.ZipFile(path).read('AndroidManifest.xml')
    # string pool at offset 8
    o = 8
    t, h, sz = struct.unpack_from('<HHI', d, o)
    cnt, scnt, flags, start, stysts = struct.unpack_from('<IIIII', d, o+8)
    utf8 = bool(flags & 256)
    offs = struct.unpack_from('<%dI' % cnt, d, o+28)
    base = o + start
    strings = []
    for x in offs:
        pp = base + x
        if utf8:
            a = d[pp]; pp += 2 if a & 0x80 else 1
            m = d[pp]; pp += 1
            if m & 0x80: m = ((m & 127) << 8) | d[pp]; pp += 1
            strings.append(d[pp:pp+m].decode('utf-8', 'ignore'))
        else:
            n = struct.unpack_from('<H', d, pp)[0]; pp += 2
            strings.append(d[pp:pp+n*2].decode('utf-16-le', 'ignore'))
    p = o + sz
    res = {}
    while p < len(d) - 8:
        t, h, sz = struct.unpack_from('<HHI', d, p)
        if t == 0x0102:  # start element
            ns, name, astart, asize, acount = struct.unpack_from('<IIHHH', d, p+16)
            # attrs at p+16+astart
            for i in range(acount):
                a = p + 16 + astart + i*asize
                ans, aname, araw, vsize, res0, vtype, vdata = struct.unpack_from('<IIIHBBI', d, a)
                nm = strings[aname]
                if vtype == 3:
                    v = strings[vdata]
                else:
                    v = vdata
                if nm in ('split', 'package', 'versionName'):
                    res[nm] = v
        if sz == 0: break
        p += sz
    return res

for f in sys.argv[1:]:
    print(f, parse(f))

import zipfile, struct, zlib, sys

SRC = 'orig/base.apk'
OUT = sys.argv[1] if len(sys.argv)>1 else 'zh_base.apk'
NEW = {'resources.arsc': open('new_res.arsc','rb').read()}

z = zipfile.ZipFile(SRC)
infos = z.infolist()
out = bytearray()
central = []

for i in infos:
    data = NEW.get(i.filename)
    if data is None:
        data = z.read(i.filename)
    ctype = i.compress_type
    crc = zlib.crc32(data) & 0xffffffff
    name = i.filename.encode('utf-8')
    extra = i.extra
    if ctype == zipfile.ZIP_DEFLATED:
        co = zlib.compressobj(9, zlib.DEFLATED, -15)
        payload = co.compress(data) + co.flush()
    else:
        payload = data
    off = len(out)
    if ctype == zipfile.ZIP_STORED:
        pad = (4 - ((off + 30 + len(name) + len(extra)) % 4)) % 4
        if pad: extra = extra + b'\x00'*pad
    dt = i.date_time
    dos_time = (dt[3]<<11)|(dt[4]<<5)|(dt[5]//2)
    dos_date = ((dt[0]-1980)<<9)|(dt[1]<<5)|dt[2]
    out += struct.pack('<IHHHHHIIIHH', 0x04034b50, i.extract_version, 0, ctype, dos_time, dos_date,
                       crc, len(payload), len(data), len(name), len(extra))
    out += name + extra + payload
    central.append(dict(name=name, ver=i.extract_version, ctype=ctype, time=dos_time, date=dos_date,
                        crc=crc, cp=len(payload), up=len(data), extra=extra, off=off,
                        int_attr=i.internal_attr, ext_attr=i.external_attr))

cd_off = len(out)
for e in central:
    out += struct.pack('<IHHHHHHIIIHHHHHII', 0x02014b50, (3<<8)|20, e['ver'], 0, e['ctype'], e['time'], e['date'],
                       e['crc'], e['cp'], e['up'], len(e['name']), len(e['extra']), 0, 0,
                       e['int_attr'], e['ext_attr'], e['off'])
    out += e['name'] + e['extra']
cd_size = len(out) - cd_off
out += struct.pack('<IHHHHIIH', 0x06054b50, 0, 0, len(central), len(central), cd_size, cd_off, 0)
open(OUT,'wb').write(out)
print('wrote', OUT, len(out), 'entries', len(central))

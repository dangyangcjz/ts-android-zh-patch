import struct
d=open('/sdcard/tailscale_check/resources.arsc','rb').read()
t0,hs,sz0=struct.unpack_from('<HHI',d,0)
off=hs
while off<len(d)-8:
    t,h,sz=struct.unpack_from('<HHI',d,off)
    if t==0x0200: break
    off+=sz if sz else 4
p=off
pkgsz=struct.unpack_from('<I',d,p+4)[0]
ts_off=struct.unpack_from('<I',d,p+268)[0]
ks_off=struct.unpack_from('<I',d,p+276)[0]
def rp(o):
    cnt,scnt,flags,start,stysts=struct.unpack_from('<IIIII',d,o+8)
    utf8=bool(flags&256)
    offs=struct.unpack_from('<%dI'%cnt,d,o+28)
    base=o+start
    out=[]
    for x in offs:
        pp=base+x
        if utf8:
            a=d[pp]; pp+= 2 if a&128 else 1
            m=d[pp]; pp+=1
            if m&128: m=((m&127)<<8)|d[pp]; pp+=1
            out.append(d[pp:pp+m].decode('utf-8','ignore'))
        else:
            m=struct.unpack_from('<H',d,pp)[0]; pp+=2
            out.append(d[pp:pp+m*2].decode('utf-16-le','ignore'))
    return out
vals=rp(hs)
keys=rp(p+ks_off)
print('keys',len(keys))
for k in keys: print('  ',k)
q=p+288
while q<p+pkgsz:
    tt,hh,ss=struct.unpack_from('<HHI',d,q)
    if ss==0: break
    if tt==0x0201:
        tid=d[q+8]
        ec=struct.unpack_from('<I',d,q+12)[0]
        estart=struct.unpack_from('<I',d,q+16)[0]
        csz=struct.unpack_from('<I',d,q+20)[0]
        lang=d[q+28:q+30]; country=d[q+30:q+32]
        print('=== type',tid,'entries',ec,'lang',lang,country)
        offs=struct.unpack_from('<%dI'%ec,d,q+hh)
        for i,o in enumerate(offs):
            if o==0xFFFFFFFF: continue
            ep=q+estart+o
            esz=struct.unpack_from('<H',d,ep)[0]
            ekey=struct.unpack_from('<I',d,ep+4)[0]
            vtype=d[ep+esz]
            vdata=struct.unpack_from('<I',d,ep+esz+4)[0]
            s=vals[vdata] if vtype==3 else 't%d/%d'%(vtype,vdata)
            print(i,keys[ekey] if ekey<len(keys) else '?%d'%ekey,'=',s)
    q+=ss

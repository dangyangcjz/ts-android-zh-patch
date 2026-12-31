import struct,json,re
d=open('base_res.arsc','rb').read()
HS=12
def rp(d,o):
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
vals=rp(d,HS)
p=HS
while p<len(d)-8:
    t,h,sz=struct.unpack_from('<HHI',d,p)
    if t==0x0200: break
    p+=sz if sz else 4
pkgsz=struct.unpack_from('<I',d,p+4)[0]
keys=rp(d,p+struct.unpack_from("<I",d,p+276)[0])
print('keys',len(keys))
q=p+288
out={}
while q<p+pkgsz:
    tt,hh,ss=struct.unpack_from('<HHI',d,q)
    if ss==0: break
    if tt==0x0201 and d[q+8]==15:
        ec=struct.unpack_from('<I',d,q+12)[0]
        estart=struct.unpack_from('<I',d,q+16)[0]
        offs=struct.unpack_from('<%dI'%ec,d,q+hh)
        for i,o in enumerate(offs):
            if o==0xFFFFFFFF: continue
            ep=q+estart+o
            esz=struct.unpack_from('<H',d,ep)[0]
            ek=struct.unpack_from('<I',d,ep+4)[0]
            vt=d[ep+esz+3]; vd=struct.unpack_from('<I',d,ep+esz+4)[0]
            out.setdefault(keys[ek],[]).append((i,vt,vd,vals[vd] if vt==3 else None))
    q+=ss
json.dump(out,open('allstrings.json','w'),ensure_ascii=False,indent=0)
print('unique keys',len(out))
lib=re.compile(r'^(abc_|m3c_|material_|call_notification_|androidx_|nav_|default_|state_|status_bar_|character_counter|clear_text|close_|copy_toast|error_icon|exposed_|fallback_|icon_content|in_progress|indeterminate|item_view_|mtrl_|not_selected|password_toggle|range_|search_menu|selected|switch_role|tab$|template_percent|tooltip_|bottomsheet_|_continue|searchview)')
app={k:v for k,v in out.items() if not lib.match(k)}
json.dump(app,open('appstrings.json','w'),ensure_ascii=False,indent=0)
print('app keys',len(app))

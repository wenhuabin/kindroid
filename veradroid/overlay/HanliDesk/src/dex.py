"""Small DEX 035 writer for the two Activity wrappers and local WebView bridge."""
import hashlib
import struct
import zlib

def pack(fmt, *args):
    return struct.pack('<' + fmt, *args)

def leb(n):
    out = bytearray()
    while n >= 128:
        out.append(128 | (n & 127))
        n >>= 7
    out.append(n)
    return out

def align(data):
    data.extend(bytes(-len(data) % 4))

def short(proto):
    return ''.join('L' if t.startswith(('L', '[')) else t for t in (proto[0], *proto[1]))

class Code:
    def __init__(self):
        self.words = []
        self.labels = {}
        self.refs = []
        self.jumps = []
        self.catch = None

    def emit(self, *words):
        self.words.extend(words)

    def ref(self, table, value):
        self.refs.append((len(self.words), table, value))
        self.emit(0)

    def string(self, reg, s):
        self.emit(0x1a | reg << 8)
        self.ref('strings', s)

    def new(self, reg, name):
        self.emit(0x22 | reg << 8)
        self.ref('types', name)

    def const(self, reg, val):
        self.emit(0x13 | reg << 8, val & 65535)

    def invoke(self, op, method, *regs):
        assert len(regs) <= 5 and all(i < 16 for i in regs)
        self.emit(op | len(regs) << 12 | (regs[4] << 8 if len(regs) == 5 else 0))
        self.ref('methods', method)
        self.emit(sum(r << (4*i) for i,r in enumerate(regs[:4])))

    def result(self, reg, obj=True):
        self.emit((0x0c if obj else 0x0a) | reg << 8)

    def label(self, name):
        self.labels[name] = len(self.words)

    def jump(self, op, name):
        self.jumps.append((len(self.words), name))
        self.emit(op, 0)

    def field(self, op, reg, instance, field):
        self.emit(op | reg << 8 | instance << 12)
        self.ref('fields', field)

def build(classes, methods, fields):
    types, strings, protos, refs = set(), set(), set(), set(methods)
    for _,_,_,code in methods.values():
        for _,kind,item in code.refs:
            if kind == 'methods': refs.add(item)
            elif kind == 'types': types.add(item)
            elif kind == 'strings': strings.add(item)
        if code.catch: types.add('Ljava/lang/Exception;')
    for owner, name, ret, args in refs:
        types.update((owner,ret,*args)); strings.add(name); protos.add((ret,args))
    for owner,name,typ in fields:
        types.update((owner,typ)); strings.add(name)
    types.update(classes); types.update(classes.values()); strings.update(types)
    strings.update(map(short,protos))
    ss=sorted(strings); si={s:i for i,s in enumerate(ss)}
    tt=sorted(types,key=si.get); ti={s:i for i,s in enumerate(tt)}
    pp=sorted(protos,key=lambda p:(ti[p[0]],tuple(ti[t] for t in p[1])))
    pi={p:i for i,p in enumerate(pp)}
    mm=sorted(refs,key=lambda m:(ti[m[0]],si[m[1]],pi[m[2:]]))
    ff=sorted(fields,key=lambda f:(ti[f[0]],si[f[1]],ti[f[2]]))
    mi={m:i for i,m in enumerate(mm)}; fi={f:i for i,f in enumerate(ff)}
    cls=sorted(classes,key=ti.get)
    off=112; sections=[]; mapped=[(0,1,0)]
    for tag,seq,width in [(1,ss,4),(2,tt,4),(3,pp,12),(4,ff,8),(5,mm,8),(6,cls,32)]:
        sections.append((len(seq),off)); mapped.append((tag,len(seq),off)); off+=len(seq)*width
    data=bytearray(off); data_start=off
    def index(section,i,raw):
        pos=sections[section][1]+i*len(raw);data[pos:pos+len(raw)]=raw
    mapped.append((0x2002,len(ss),len(data)))
    for i,s in enumerate(ss):
        index(0,i,pack('I',len(data))); raw=s.encode('utf8');data.extend(leb(len(s.encode('utf-16-le'))//2)+raw+b'\0')
    for i,t in enumerate(tt):index(1,i,pack('I',si[t]))
    lists={};align(data);start=len(data)
    for i,(ret,args) in enumerate(pp):
        if args and args not in lists:
            align(data);lists[args]=len(data);data.extend(pack('I',len(args))+b''.join(pack('H',ti[x]) for x in args))
        index(2,i,pack('III',si[short((ret,args))],ti[ret],lists.get(args,0)))
    mapped.append((0x1001,len(lists),start))
    for i,(o,n,t) in enumerate(ff):index(3,i,pack('HHI',ti[o],ti[t],si[n]))
    for i,(o,n,r,a) in enumerate(mm):index(4,i,pack('HHI',ti[o],pi[(r,a)],si[n]))
    align(data);mapped.append((0x2001,len(methods),len(data))); offsets={}
    for m in sorted(methods,key=mi.get):
        flags,regs,ins,c=methods[m];align(data);offsets[m]=len(data);w=c.words[:]
        tables={'strings':si,'types':ti,'methods':mi,'fields':fi}
        for pos,kind,item in c.refs:w[pos]=tables[kind][item]
        for pos,dest in c.jumps:w[pos+1]=(c.labels[dest]-pos)&65535
        data.extend(pack('HHHHII',regs,ins,5,int(bool(c.catch)),0,len(w))+pack('H'*len(w),*w))
        if c.catch:
            if len(w)%2:data.extend(b'\0\0')
            a,b,h=map(c.labels.get,c.catch)
            data.extend(pack('IHH',a,b-a,1)+leb(1)+leb(1)+leb(ti['Ljava/lang/Exception;'])+leb(h))
    mapped.append((0x2000,len(cls),len(data)))
    for i,o in enumerate(cls):
        at=len(data);fs=[f for f in ff if f[0]==o];direct=[];virt=[]
        for m in sorted(methods,key=mi.get):
            if m[0]==o:(direct if m[1]=='<init>' or methods[m][0]&8 else virt).append(m)
        data.extend(leb(0)+leb(len(fs))+leb(len(direct))+leb(len(virt)))
        prev=0
        for f in fs:data.extend(leb(fi[f]-prev)+leb(1));prev=fi[f]
        for group in [direct,virt]:
            prev=0
            for m in group:
                data.extend(leb(mi[m]-prev)+leb(methods[m][0])+leb(offsets[m]));prev=mi[m]
        index(5,i,pack('8I',ti[o],1,ti[classes[o]],0,0xffffffff,0,at,0))
    align(data);mapoff=len(data);mapped.append((0x1000,1,mapoff));data.extend(pack('I',len(mapped)))
    for tag,count,pos in sorted(mapped,key=lambda a:a[2]):data.extend(pack('HHII',tag,0,count,pos))
    data[:112]=b'dex\n035\0'+bytes(24)+pack('20I',len(data),112,0x12345678,0,0,mapoff,*[n for sec in sections for n in sec],len(data)-data_start,data_start)
    data[12:32]=hashlib.sha1(data[32:]).digest();data[8:12]=pack('I',zlib.adler32(data[12:]))
    return bytes(data)

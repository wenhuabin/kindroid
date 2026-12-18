"""Package and JAR-sign an Android 7 APK using Python and OpenSSL."""
import base64,hashlib,os,subprocess,tempfile,zipfile
from pathlib import Path
from dex import pack
from activities import dex_bytes

ROOT=Path(__file__).resolve().parents[1]
PKG='ink.hanli.desk'
NS='http://schemas.android.com/apk/res/android'
NONE=0xffffffff
def manifest():
    ids={'theme':0x01010000,'label':0x01010001,'name':0x01010003,'exported':0x01010010,
         'launchMode':0x0101001d,'taskAffinity':0x01010012,'excludeFromRecents':0x01010017,'minSdkVersion':0x0101020c,
         'versionCode':0x0101021b,'versionName':0x0101021c,'targetSdkVersion':0x01010270}
    strings=list(sorted(ids,key=ids.get))
    def idx(s):
        if s not in strings:strings.append(s)
        return strings.index(s)
    def chunk(tag,hs,head,body=b''):
        return pack('HHI',tag,hs,8+len(head)+len(body))+head+body
    def node(tag,body):
        return chunk(tag,16,pack('II',1,NONE),body)
    uri=idx(NS);prefix=idx('android');nodes=[node(0x100,pack('II',prefix,uri))]
    def start(tag,**attrs):
        block=b''
        for k,v in sorted(attrs.items(),key=lambda pair:ids.get(pair[0],0)):
            n=idx(k); raw=NONE
            if isinstance(v,bool): typ=18; val=0xffffffff if v else 0
            elif isinstance(v,int):typ=1 if k=='theme' else 16;val=v
            else:typ=3;raw=val=idx(v)
            block+=pack('IIIHBBI',uri if k in ids else NONE,n,raw,8,0,typ,val)
        nodes.append(node(0x102,pack('II6H',NONE,idx(tag),20,20,len(attrs),0,0,0)+block))
    def end(tag):nodes.append(node(0x103,pack('II',NONE,idx(tag))))
    start('manifest',package=PKG,versionCode=9,versionName='0.9')
    start('uses-sdk',minSdkVersion=24,targetSdkVersion=25);end('uses-sdk')
    start('application',label='韩立桌面',theme=0x01030011)
    start('activity',name='.Desk',exported=True,launchMode=2)
    start('intent-filter');start('action',name='android.intent.action.MAIN');end('action')
    start('category',name='android.intent.category.LAUNCHER');end('category');end('intent-filter')
    start('intent-filter');start('action',name='android.intent.action.MAIN');end('action')
    for category in ('HOME','DEFAULT'):
        start('category',name='android.intent.category.'+category);end('category')
    end('intent-filter');end('activity')
    start('activity',name='.Panel',exported=True,taskAffinity=PKG+'.panel',excludeFromRecents=True);end('activity')
    end('application');end('manifest');nodes.append(node(0x101,pack('II',prefix,uri)))
    offsets=[];raw=b''
    for s in strings:
        encoded=s.encode('utf-16-le');offsets.append(len(raw));raw+=pack('H',len(encoded)//2)+encoded+b'\0\0'
    raw+=bytes(-len(raw)%4)
    pool=chunk(1,28,pack('5I',len(strings),0,0,28+4*len(strings),0),pack('I'*len(strings),*offsets)+raw)
    res=chunk(0x180,8,b'',pack('I'*len(ids),*sorted(ids.values())))
    return chunk(3,8,b'',pool+res+b''.join(nodes))
def digest(b):return base64.b64encode(hashlib.sha256(b).digest())
def sign(key,cert):
    files={'AndroidManifest.xml':manifest(),'classes.dex':dex_bytes()}
    for p in sorted((ROOT/'assets').iterdir()):
        if not p.name.startswith('.'): files['assets/'+p.name]=p.read_bytes()
    sections={n:b'Name: '+n.encode()+b'\r\nSHA-256-Digest: '+digest(b)+b'\r\n\r\n' for n,b in files.items()}
    mf=b'Manifest-Version: 1.0\r\n\r\n'+b''.join(sections.values())
    sf=b'Signature-Version: 1.0\r\nSHA-256-Digest-Manifest: '+digest(mf)+b'\r\n\r\n'
    for n,b in sections.items():sf+=b'Name: '+n.encode()+b'\r\nSHA-256-Digest: '+digest(b)+b'\r\n\r\n'
    sig=subprocess.run(['openssl','smime','-sign','-binary','-noattr','-md','sha256','-outform','DER','-signer',cert,'-inkey',key],input=sf,stdout=subprocess.PIPE,check=True).stdout
    files.update({'META-INF/MANIFEST.MF':mf,'META-INF/DESK.SF':sf,'META-INF/DESK.RSA':sig})
    target=ROOT/'HanliDesk.apk'
    with tempfile.NamedTemporaryFile(dir=ROOT,delete=False) as f:
        with zipfile.ZipFile(f,'w',zipfile.ZIP_DEFLATED) as z:
            for n,b in files.items():z.writestr(n,b)
        f.flush();os.fsync(f.fileno())
    os.replace(f.name,target)
if __name__=='__main__':
    import sys
    sign(*sys.argv[1:])

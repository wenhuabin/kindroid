"""Dalvik source for the local HTML UI. The only native operations are listed below."""
from dex import Code, build
def jt(path): return 'L'+path+';'
ACT=jt('android/app/Activity'); CTX=jt('android/content/Context')
DESK=jt('ink/hanli/desk/Desk'); PANEL=jt('ink/hanli/desk/Panel'); BRIDGE=jt('ink/hanli/desk/LocalChrome')
WEB=jt('android/webkit/WebView'); CHROME=jt('android/webkit/WebChromeClient'); SETTINGS=jt('android/webkit/WebSettings')
RESULT=jt('android/webkit/JsPromptResult'); S=jt('java/lang/String'); FILE=jt('java/io/File'); FD=jt('java/io/FileDescriptor')
SCANNER=jt('java/util/Scanner'); OS=jt('android/system/Os'); WINDOW=jt('android/view/Window')
MANAGER=jt('android/content/pm/PackageManager'); INTENT=jt('android/content/Intent'); BUNDLE=jt('android/os/Bundle')
classes={DESK:ACT,PANEL:ACT,BRIDGE:CHROME}; fields=[(BRIDGE,'owner',ACT),(DESK,'content',WEB)]
methods={}
def method(owner,name,ret,args,flags,regs):
    c=Code();methods[owner,name,ret,tuple(args)]=(flags,regs,len(args)+(0 if flags&8 else 1),c);return c
def call(c,op,owner,name,ret,args,*regs):
    c.invoke(op,(owner,name,ret,tuple(args)),*regs)
virtual,direct,static,supercall=0x6e,0x70,0x71,0x6f
for owner,parent in classes.items():
    args=[ACT] if owner==BRIDGE else []
    c=method(owner,'<init>','V',args,0x10001,1+len(args))
    call(c,direct,parent,'<init>','V',[],0)
    if args:c.field(0x5b,1,0,fields[0])
    c.emit(0x0e)
for owner in [DESK,PANEL]:
    c=method(owner,'onCreate','V',[BUNDLE],4,8)
    call(c,supercall,ACT,'onCreate','V',[BUNDLE],6,7)
    c.const(0,1);call(c,virtual,ACT,'requestWindowFeature','Z',['I'],6,0)
    call(c,virtual,ACT,'getWindow',WINDOW,[],6);c.result(1)
    c.const(0,1024);call(c,virtual,WINDOW,'addFlags','V',['I'],1,0)
    if owner==PANEL:
        c.const(0,48);call(c,virtual,WINDOW,'setGravity','V',['I'],1,0)
        call(c,virtual,CTX,'getResources',jt('android/content/res/Resources'),[],6);c.result(2)
        call(c,virtual,jt('android/content/res/Resources'),'getDisplayMetrics',jt('android/util/DisplayMetrics'),[],2);c.result(2)
        c.field(0x52,3,2,(jt('android/util/DisplayMetrics'),'heightPixels','I'))
        c.emit(0xda | 3<<8,3 | 8<<8, 0xdb | 3<<8,3 | 9<<8) # mul-int/lit8; div-int/lit8
        c.const(0,-1);call(c,virtual,WINDOW,'setLayout','V',['I','I'],1,0,3)
    c.new(2,WEB);call(c,direct,WEB,'<init>','V',[CTX],2,6)
    if owner==DESK:c.field(0x5b,2,6,fields[1])
    c.new(3,BRIDGE);call(c,direct,BRIDGE,'<init>','V',[ACT],3,6)
    call(c,virtual,WEB,'setWebChromeClient','V',[CHROME],2,3)
    call(c,virtual,WEB,'getSettings',SETTINGS,[],2);c.result(3);c.const(0,1)
    call(c,virtual,SETTINGS,'setJavaScriptEnabled','V',['Z'],3,0)
    c.const(0,0)
    for feature in ['setAllowContentAccess','setAllowUniversalAccessFromFileURLs','setAllowFileAccessFromFileURLs']:
        call(c,virtual,SETTINGS,feature,'V',['Z'],3,0)
    c.string(0,'file:///android_asset/index.html'+('#panel' if owner==PANEL else ''))
    call(c,virtual,WEB,'loadUrl','V',[S],2,0)
    call(c,virtual,ACT,'setContentView','V',[jt('android/view/View')],6,2);c.emit(0x0e)
# A singleTask launcher can already be open on Settings. Return to the home tab.
c=method(DESK,'onNewIntent','V',[INTENT],4,4)
call(c,supercall,ACT,'onNewIntent','V',[INTENT],2,3)
c.field(0x54,0,2,fields[1])
c.string(1,'file:///android_asset/index.html')
call(c,virtual,WEB,'loadUrl','V',[S],0,1);c.emit(0x0e)
# Read known Mini status files. Scanner closes before returning.
c=method(BRIDGE,'readText',S,[S],9,4)
c.new(0,FILE);call(c,direct,FILE,'<init>','V',[S],0,3)
c.new(1,SCANNER);c.string(2,'UTF-8');call(c,direct,SCANNER,'<init>','V',[FILE,S],1,0,2)
c.string(2,'\\A');call(c,virtual,SCANNER,'useDelimiter',SCANNER,[S],1,2)
call(c,virtual,SCANNER,'hasNext','Z',[],1);c.result(2,False);c.jump(0x38|2<<8,'empty')
call(c,virtual,SCANNER,'next',S,[],1);c.result(2);c.jump(0x29,'end')
c.label('empty');c.string(2,'');c.label('end');call(c,virtual,SCANNER,'close','V',[],1);c.emit(0x11|2<<8)
# Nonblocking FIFO writes, including when no host worker is listening.
c=method(BRIDGE,'send','V',[S,S],9,7)
c.const(1,2049);c.const(2,0)
call(c,static,OS,'open',FD,[S,'I','I'],5,1,2);c.result(0)
c.label('try');c.string(1,'\n');call(c,virtual,S,'concat',S,[S],6,1);c.result(1)
call(c,virtual,S,'getBytes','[B',[],1);c.result(1)
c.emit(0x21 | 3<<8 | 1<<12)
call(c,static,OS,'write','I',[FD,'[B','I','I'],0,1,2,3)
c.label('close');call(c,static,OS,'close','V',[FD],0);c.emit(0x0e)
c.label('failure');c.emit(0x0d|4<<8);call(c,static,OS,'close','V',[FD],0);c.emit(0x27|4<<8);c.catch=('try','close','failure')
# JS prompt(url,message,argument) bridge, local asset origin only.
c=method(BRIDGE,'onJsPrompt','Z',[WEB,S,S,S,RESULT],1,13) # this=7, url=9, msg=10, arg=11, result=12
c.label('try');c.string(1,r'file:///android_asset/index\.html(#panel)?')
call(c,virtual,S,'matches','Z',[S],9,1);c.result(0,False);c.jump(0x38,'deny')
paths={'battery':'ctl/hanli-battery','tree':'ctl/hanli-tree.b64','status':'ctl/status','settings':'settings','updateResult':'ctl/hanli-update.result','cacheResult':'ctl/mini-clean.result'}
for action in [*paths,'command','preference','read','desktop','close']:
    c.string(1,action);call(c,virtual,S,'equals','Z',[jt('java/lang/Object')],1,10);c.result(0,False);c.jump(0x38,'next_'+action)
    if action in paths:
        c.string(1,'/dev/kfb/'+paths[action]);call(c,static,BRIDGE,'readText',S,[S],1);c.result(2);c.jump(0x29,'reply')
    elif action in ['command','preference']:
        expr=(r'(status|wm_up|wm_down|fl_up|fl_down|clear|invert|wifi [01]|mode_fast|mode_clear|rotate (0|90|180|270)|mini-clean-cache|exit|quit_full|panelclean (open|close) 0 0 [0-9]{1,5} [0-9]{1,5})'
              if action=='command' else r'READY|BATTERY|CHECK_UPDATE|(KFB_(FLASH|CONTRAST|ANIM_MODE|SMOOTH|AUTO_ROTATE)|PAGE_KEYS_SWAP)=[0-9.]{1,4}')
        c.string(1,expr);call(c,virtual,S,'matches','Z',[S],11,1);c.result(0,False);c.jump(0x38,'deny')
        c.string(1,'/dev/kfb/ctl/'+('cmd' if action=='command' else 'hanli-pref'))
        call(c,static,BRIDGE,'send','V',[S,S],1,11);c.jump(0x29,'ok')
    elif action=='desktop':
        c.field(0x54,1,7,fields[0])
        c.new(2,INTENT);call(c,direct,INTENT,'<init>','V',[],2)
        c.string(3,'ink.hanli.desk');c.string(4,'ink.hanli.desk.Desk')
        call(c,virtual,INTENT,'setClassName',INTENT,[S,S],2,3,4)
        c.emit(0x15 | 3<<8,0x1000) # FLAG_ACTIVITY_NEW_TASK
        call(c,virtual,INTENT,'addFlags',INTENT,['I'],2,3)
        call(c,virtual,ACT,'startActivity','V',[INTENT],1,2)
        call(c,virtual,ACT,'finish','V',[],1);c.jump(0x29,'ok')
    elif action=='read':
        c.field(0x54,1,7,fields[0]);call(c,virtual,CTX,'getPackageManager',MANAGER,[],1);c.result(2)
        c.string(3,'com.tencent.weread.eink');call(c,virtual,MANAGER,'getLaunchIntentForPackage',INTENT,[S],2,3);c.result(2)
        c.jump(0x38|2<<8,'deny');call(c,virtual,ACT,'startActivity','V',[INTENT],1,2);c.jump(0x29,'ok')
    else:
        c.field(0x54,1,7,fields[0]);call(c,virtual,ACT,'finish','V',[],1);c.jump(0x29,'ok')
    c.label('next_'+action)
c.label('deny');c.string(2,'ERR');c.jump(0x29,'reply')
c.label('ok');c.string(2,'OK');c.label('reply')
call(c,virtual,RESULT,'confirm','V',[S],12,2);c.const(0,1);c.emit(0x0f)
c.label('failed');c.emit(0x0d|3<<8);c.string(2,'ERR');call(c,virtual,RESULT,'confirm','V',[S],12,2);c.const(0,1);c.emit(0x0f)
c.catch=('try','failed','failed')

# Restore the reader's panel waveform on Android Back and lifecycle dismissal, too.
c=method(PANEL,'onDestroy','V',[],4,6)
call(c,supercall,ACT,'onDestroy','V',[],5)
c.label('try')
call(c,virtual,ACT,'getWindow',WINDOW,[],5);c.result(0)
VIEW=jt('android/view/View')
call(c,virtual,WINDOW,'getDecorView',VIEW,[],0);c.result(0)
c.string(1,'panelclean close 0 0 ')
for dimension in ['getWidth','getHeight']:
    call(c,virtual,VIEW,dimension,'I',[],0);c.result(2,False)
    call(c,static,S,'valueOf',S,['I'],2);c.result(2)
    call(c,virtual,S,'concat',S,[S],1,2);c.result(1)
    if dimension=='getWidth':
        c.string(2,' ');call(c,virtual,S,'concat',S,[S],1,2);c.result(1)
c.string(0,'/dev/kfb/ctl/cmd');call(c,static,BRIDGE,'send','V',[S,S],0,1)
c.label('done');c.emit(0x0e);c.label('failed');c.emit(0x0d|3<<8,0x0e)
c.catch=('try','done','failed')

def dex_bytes():
    # The field table includes both referenced platform fields and our one declared field.
    return build(classes,methods,fields+[(jt('android/util/DisplayMetrics'),'heightPixels','I')])

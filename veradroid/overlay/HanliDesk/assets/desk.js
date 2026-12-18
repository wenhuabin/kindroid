(function () {
'use strict';
var statusTimer;
var panel = location.hash === '#panel', value = {}, clockTimer, refreshTimer, resultTimer, noteTimer;
function el(id) { return document.getElementById(id); }
function bridge(op, arg) { return window.prompt(op, arg || '') || ''; }
function notify(text) {
    clearTimeout(noteTimer); el('message').textContent=text; el('message').hidden=!text;
    if (text) noteTimer=setTimeout(function(){notify('');},4500);
}
function send(op, arg) {
    if (bridge(op,arg) !== 'OK') {notify('操作未完成，请重新打开面板后再试'); return false;}
    return true;
}
function parse(text) {
    text.split(/\r?\n/).forEach(function(line){
        var i=line.indexOf('=');
        if(i>0) value[line.slice(0,i)]=line.slice(i+1);
    });
}
function unit(key) { return value[key] == null ? '—' : value[key]; }
function button(label, action, active) {
    var b=document.createElement('button'); b.textContent=label; b.onclick=action;
    if(active!==undefined)b.setAttribute('aria-pressed',String(active));
    return b;
}
function addRow(label) {
    var row=document.createElement('div'), name=document.createElement('span'), box=document.createElement('div');
    row.className='row'; name.textContent=label; box.className='controls';
    row.appendChild(name);row.appendChild(box);el('rows').appendChild(row);return box;
}
function step(label,key,fn) {
    var box=addRow(label), n=document.createElement('span');n.textContent=unit(key);
    box.appendChild(button('−',function(){fn(-1);}));box.appendChild(n);box.appendChild(button('＋',function(){fn(1);}));
}
function choices(label,key,items,fn) {
    var box=addRow(label);
    items.forEach(function(item){box.appendChild(button(item[1],function(){fn(item[0]);},value[key]===item[0]));});
}
function refresh(){clearTimeout(refreshTimer);refreshTimer=setTimeout(load,450);}
function cmd(s){
    if(!send('command',s))return;
    if(/^(wm_|fl_|wifi )/.test(s))send('command','status');
    refresh();
    if(s==='status'||/^(wm_|fl_|wifi )/.test(s)){
        clearTimeout(statusTimer);
        statusTimer=setTimeout(function(){if(!el('settings').hidden && !document.hidden)load();},2200);
    }
}
function pref(k,v){if(send('preference',k+'='+v))refresh();}
function toggle(label,key,on) {
    var box=addRow(label), current=value[key], enabled=Number(current)>0;
    box.appendChild(button(current==null?'—':enabled?'开启':'关闭',function(){pref(key,enabled?'0':on);}));
}
function action(label,fn){var b=button(label,fn);b.className='action';el('rows').appendChild(b);}
function cycle(key,values){
    var i=values.indexOf(value[key]);pref(key,values[(i+1)%values.length]);
}
function ask(text,fn){if(window.confirm(text))fn();}
function monitor(op) {
    clearTimeout(resultTimer);var n=0;
    function poll(){var s=bridge(op);if(s && s!=='ERR'){notify(s.replace(/^[A-Z]+\|/,''));if(!/^RUN\|/.test(s))return;}
        if(++n<60)resultTimer=setTimeout(poll,1000);else notify('等待结果超时');}
    resultTimer=setTimeout(poll,800);
}
function load() {
    var view=el('settings'), pos=view.scrollTop;
    value={};parse(bridge('status'));parse(bridge('settings'));el('rows').textContent='';
    step('前光亮度','light',function(d){cmd(d>0?'fl_up':'fl_down');});
    step('暖光','warmth',function(d){cmd(d>0?'wm_up':'wm_down');});
    addRow('Wi-Fi').appendChild(button(value.wifi==null?'—':value.wifi==='0'?'关闭':value.ssid||'开启',function(){cmd('wifi '+(value.wifi==='1'?'0':'1'));}));
    choices('刷新模式','KFB_SMOOTH',[['4','极速'],['2','均衡'],['3','清晰']],function(v){pref('KFB_SMOOTH',v);});
    step('对比度','KFB_CONTRAST',function(d){var n=Number(value.KFB_CONTRAST);if(isFinite(n))pref('KFB_CONTRAST',Math.min(2.5,Math.max(1,n+d*.1)).toFixed(1));});
    var pages=value.KFB_FLASH;
    addRow('自动全刷').appendChild(button(pages==null?'—':pages==='0'?'关闭':pages+' 页',function(){cycle('KFB_FLASH',['0','4','8','12','16']);}));
    action('全刷清残影',function(){cmd('clear');});
    addRow('反色夜间').appendChild(button(value.KFB_INVERT==null?'—':value.KFB_INVERT==='1'?'开启':'关闭',function(){cmd('invert');}));
    toggle('翻页动画','KFB_ANIM_MODE','1');
    choices('翻页键','PAGE_KEYS_SWAP',[['0','默认'],['1','对调']],function(v){pref('PAGE_KEYS_SWAP',v);});
    choices('屏幕方向','KFB_ROTATE',[['0','竖屏'],['90','横屏'],['180','倒竖'],['270','反横']],function(v){
        if(v!==value.KFB_ROTATE)ask('切换方向可能需要重启阅读系统，继续吗？',function(){cmd('rotate '+v);});
    });
    toggle('重力感应','KFB_AUTO_ROTATE','1');
    action('清理缓存',function(){ask('清理微信读书缓存？',function(){if(send('command','mini-clean-cache')){notify('正在清理…');monitor('cacheResult');}});});
    action('检查更新',function(){if(send('preference','CHECK_UPDATE')){notify('正在检查版本…');monitor('updateResult');}});
    action('返回 Kindle',function(){cmd('exit');});
    action('完全退出',function(){ask('关闭 Android 并返回 Kindle？',function(){cmd('quit_full');});});
    view.scrollTop=pos;
}
var batteryTimer;
function displayBattery(){
    var level=bridge('battery').trim();
    el('battery').hidden=!/^(100|[1-9]?[0-9])$/.test(level);
    if(el('battery').hidden)return;
    el('batteryPercent').textContent=level+'%';
    el('batteryFill').value=Number(level);
}
function tick(){
    clearTimeout(batteryTimer);
    displayBattery();
    bridge('preference','BATTERY');
    batteryTimer=setTimeout(displayBattery,1500);
    var t=new Date(), pad=function(n){return n<10?'0'+n:String(n);};
    el('date').textContent=t.getFullYear()+'年'+(t.getMonth()+1)+'月'+t.getDate()+'日　星期'+'日一二三四五六'[t.getDay()];
    el('time').textContent=pad(t.getHours())+':'+pad(t.getMinutes());
    clearTimeout(clockTimer);clockTimer=setTimeout(tick,(60-t.getSeconds())*1000-t.getMilliseconds()+10);
}
function show(home){
    el('home').hidden=!home;el('settings').hidden=home;
    el('tabHome').className=home?'selected':'';el('tabSettings').className=home?'':'selected';
    if(home)tick();else {clearTimeout(clockTimer);clearTimeout(batteryTimer);cmd('status');load();}
}
function clean(phase){var w=Math.round(innerWidth*devicePixelRatio),h=Math.round(innerHeight*devicePixelRatio);
    send('command','panelclean '+phase+' 0 0 '+w+' '+h);}
el('tabHome').onclick=function(){show(true);};el('tabSettings').onclick=function(){show(false);};
el('reader').onclick=function(){if(!send('read'))notify('微信读书未安装或无法打开');};
el('toDesk').onclick=function(){send('desktop');};
el('close').onclick=function(){send('close');};
if(panel){document.body.className='panel';el('heading').textContent='控制面板';el('tabs').hidden=true;el('toDesk').hidden=false;el('close').hidden=false;clean('open');}
document.addEventListener('visibilitychange',function(){if(document.hidden){clearTimeout(batteryTimer);clearTimeout(clockTimer);clearTimeout(refreshTimer);}else if(!el('home').hidden)tick();else{cmd('status');load();}});
// The native splash has separate bands of ink for the wordmark and illustration.
function drawNativeTree(image){
    var source=document.createElement('canvas');
    var w=source.width=image.naturalWidth, h=source.height=image.naturalHeight;
    var ctx=source.getContext('2d');
    ctx.drawImage(image,0,0);
    var pixels=ctx.getImageData(0,0,w,h).data;
    var top=0,bottom=0,start=-1,last=-1;
    for(var y=0;y<h;y++){
        var ink=0;
        for(var x=0;x<w;x++){
            var i=(y*w+x)*4;
            if(pixels[i+3]>96 && pixels[i]<208 && ++ink>=2)break;
        }
        if(ink>=2){
            if(start<0 || y-last>Math.max(2,Math.round(h*.003)))start=y;
            last=y;
            if(y+1-start>bottom-top){top=start;bottom=y+1;}
        }
    }
    if(bottom<=top)return;
    // Keep the firmware image width and leave five source pixels above the tabs.
    top=Math.max(0,top-2);
    var cropHeight=bottom-top;
    var tree=el('nativeTree');
    tree.width=w;tree.height=cropHeight+5;
    tree.getContext('2d').drawImage(source,0,top,w,cropHeight,0,0,w,cropHeight);
    tree.hidden=false;
}
if(!panel){
    var tree=bridge('tree');
    if(tree.indexOf('iVBORw0KGgo')===0){
        var splash=new Image();
        splash.onload=function(){drawNativeTree(splash);};
        splash.src='data:image/png;base64,'+tree;
    }
}
show(!panel);
if(!panel)bridge('preference','READY');
})();

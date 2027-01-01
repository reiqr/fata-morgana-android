"""Real-device UI checks for this collection on the dedicated 1280x720, 240dpi AVDs.
No commands are sent to the story engine directly. Keeps the actual device frames for review.
Run only against disposable local app data: the first pass writes SAVE 1 in each work.
"""
import argparse,subprocess as sp,sys,re,time,os,io
from pathlib import Path
import numpy as np
from PIL import Image
from soundcheck import check
from xp3 import TITLES, archives
APP='local.morgana.collection'
HOME=APP+'/org.github.krkr2.CollectionActivity'
# Centre of the right-hand pillarbox at 1280x720, in the reference 800x450 coordinates.
RAIL_X=750
ALL=list(TITLES)
ROWS=[65,122,218,259,300,340,381]
SPEED=[313,335,357,378,428,450,476]
TRACK=['女中のテーマピアノソロ','serie de fragmento_short','女中のテーマピアノソロ',
       'BGM3-未来ある若者たち','緑茶','緑茶','i76008_busy_now']
FIRST=[340,215,163,137,104,112,89]
START=[(608,247),(402,230),(608,247)]
TITLE_LOAD=[(608,289),(402,366),(608,289)]
ADB=str(Path(os.environ['ANDROID_HOME'])/'platform-tools/adb.exe')
def note(*a):print(time.strftime('%H:%M:%S'),*a,flush=True)
def adb(*args,timeout=28):
    return sp.check_output([ADB,'-s',device,*args],timeout=timeout)
def shell(cmd,timeout=28):
    return adb('shell',cmd,timeout=timeout).decode('utf8','replace').strip()
def touch(x,y,delay=.8):
    shell('input tap %d %d'%(round(1.6*x),round(1.6*y)))
    time.sleep(delay)
def repeat(n):
    shell('for i in $(seq 1 %d); do input tap 433 446; sleep .16; done'%n)
def current():
    return shell('dumpsys window |grep mCurrentFocus')
def logs(n=580):
    data=shell('logcat --pid=%s -d -t %d KrKr2Engine:I KrKr2Gpu:W KrKr2Tjs2:W AndroidRuntime:E "*:S"'%(pid,n))
    if re.search('An exception occurred at|Script exception raised|FATAL EXCEPTION|Fatal signal',data):
        raise RuntimeError('engine exception '+data[-260:])
    return data
def await_log(expr,sec=30,taps=0):
    deadline=time.monotonic()+sec
    while time.monotonic()<deadline:
        data=logs()
        if re.search(expr,data,re.I):return data
        if taps:repeat(taps)
        else:time.sleep(.65)
    raise RuntimeError(f'no {expr} / {data[-195:]}')
def frame(name):
    b=adb('exec-out','screencap','-p')
    data=np.asarray(Image.open(io.BytesIO(b)).convert('RGB'),dtype=np.int16)
    assert data.shape==(720,1280,3),data.shape
    (folder/(name+'.png')).write_bytes(b)
    return data
def read(name):
    return np.asarray(Image.open(folder/(name+'.png')).convert('RGB'),dtype=np.int16)
def diff(a,b,box=(185,545,1093,683)):
    x,y,r,d=box
    return int((abs(a[y:d,x:r]-b[y:d,x:r]).max(2)>37).sum())
def record_start(label,length):
    path=folder/(label+'.webm')
    remote='T:/'+path.relative_to('test-env').as_posix()
    if path.exists():raise FileExistsError(path)
    reply=adb('emu','screenrecord','start','--size','320x180','--fps','6','--time-limit',str(length),remote)
    assert b'OK' in reply,reply
def record_end():
    result=adb('emu','screenrecord','stop')
    time.sleep(.65)
    if b'OK' not in result:note('record status',result)
def package():
    result=shell('pidof '+APP+':game || true')
    return result if result.isdigit() else ''
def launch(idx,restoring=False):
    global pid
    if 'CollectionActivity' not in current():raise RuntimeError(current())
    if idx==0:frame('menu')
    touch(593,ROWS[idx],.25)
    limit=time.monotonic()+48
    while not (pid:=package()):
        if time.monotonic()>limit:raise RuntimeError('preparation / launch timeout')
        time.sleep(.5)
    note('launched',ALL[idx],pid)
    if idx==3 and not restoring:record_start('movie',45)
    await_log(r'first\.ks :',32)
    if idx<3:
        await_log(r'title\.ks : \[s\]',50,3)
        time.sleep(1.3)
        if restoring:
            touch(*TITLE_LOAD[idx],3.6)
            return
        frame('title')
        record_start('music',6)
        time.sleep(7)
        if idx==2:record_start('voice',86)
        touch(*START[idx],1.7)
    if idx==3:
        await_log(r'playvideo',30)
        time.sleep(2.3)
        frame('film-reload' if restoring else 'film')
    line=archives(ALL[idx])[1].text('scenario/scenariofd.ks' if idx==1 else 'scenario/scenario.ks').splitlines()[FIRST[idx]]
    # Let the story reach its first wait via the same mid-screen taps a reader uses.
    expr=re.escape(line.strip()[:8])
    if idx in (2,3):await_log(expr,150)
    else:await_log(expr,105,3)
    time.sleep(2.5)
    if idx in (2,3) and not restoring:record_end()
    if not restoring and idx>=3:
        record_start('music',6)
        time.sleep(7)
    if restoring:touch(RAIL_X,225,1.7)
def exit_story():
    touch(RAIL_X,34,.8)
    touch(595,261,1.2)
    end=time.monotonic()+10
    while package() and time.monotonic()<end:time.sleep(.4)
    assert 'CollectionActivity' in current() and not package(),current()
    note('back to collection')
def dialog(name):
    # A host animation or storage I/O may defer the Android dialog by several frames.
    deadline=time.monotonic()+6
    while time.monotonic()<deadline:
        d=frame(name)
        if np.max(np.std(d[355:388,300:950],axis=(0,1)))<=8 and 32<d[372,500,0]<95:return
        time.sleep(.4)
    raise RuntimeError('unexpected confirmation panel: '+name)
def settings(idx,verify=False):
    touch(RAIL_X,270,1.85)
    pic=frame('settings-reopened' if verify else 'settings-initial')
    slider=(466,377,954,426)
    if not verify:
        shell('input swipe 643 400 %d 400 550'%int(SPEED[idx]*1.6))
        time.sleep(.6)
        b=frame('settings-changed')
        note('slider changed pixels',diff(pic,b,slider))
        if diff(pic,b,slider)<65:raise RuntimeError('slider did not change')
    else:
        change=diff(read('settings-initial'),pic,slider)
        same=diff(read('settings-changed'),pic,slider)
        note('restored slider changed-vs-default / diff-from-saved',change,same)
        if change<=same:raise RuntimeError('setting not restored')
    touch(287,161,1.8)
def back():
    shell('input keyevent 4')
    time.sleep(.7)
def save():
    touch(RAIL_X,177,1.7)
    frame('empty-slot')
    touch(311,55,.75)
    dialog('save-dialog')
    touch(602,263,1.6)
    saved=frame('saved')
    count=diff(read('empty-slot'),saved,(409,33,866,150))
    if count<380:raise RuntimeError('slot did not change')
    note('save slot changed pixels',count)
    touch(181,433,1.65)
def load(phase):
    frame('slot-'+phase)
    touch(310,58,.75)
    dialog('load-dialog-'+phase)
    touch(602,263,2.9)
    img=frame('loaded-'+phase)
    old=read('checkpoint')
    changed=diff(old,read('advanced'))
    new=diff(old,img)
    text=logs(450)
    tags=re.findall(r'(?:scenario(?:FD)?\.ks : )[^:\n]*: (\*[a-z0-9_]+)',text,re.I)
    note('load',phase,'advanced / restored diff',changed,new,'labels',tags[-2:])
    if new>=max(290,changed*.55):
        raise RuntimeError('restored frame requires review')
def first_pass(idx):
    launch(idx)
    if idx in (1,2,3,4,5,6):
        repeat([0,6,4,4,3,4,3][idx])
        time.sleep(2.6)
    else:
        repeat(4);time.sleep(1.6)
    before=frame('before-back')
    back()
    hidden=frame('hidden')
    back()
    visible=frame('visible')
    note('back toggle',diff(before,hidden),diff(before,visible))
    if diff(before,hidden)<160 or diff(before,visible)>diff(before,hidden)*.5:raise RuntimeError('back not reversible')
    settings(idx)
    frame('checkpoint')
    save()
    repeat(5);time.sleep(2)
    advanced=frame('advanced')
    if diff(read('checkpoint'),advanced)<100:raise RuntimeError('text did not advance')
    touch(RAIL_X,224,1.7)
    load('local')
    exit_story()
def restart_pass(idx):
    launch(idx,True)
    load('restart')
    settings(idx,True)
    exit_story()
def audio(idx):
    note('music',check(folder/'music.webm',ALL[idx],TRACK[idx]))
    if idx==2:
        for n in range(1,6):note('voice',check(folder/'voice.webm','ninki','ninki'+str(n)))
    if idx==3:note('film',check(folder/'movie.webm','ninki2','yukkurimoru'))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('phase',choices=['init','restart','audio'])
    parser.add_argument('works',nargs='+',choices=ALL)
    parser.add_argument('--run',default='release')
    parser.add_argument('--serial',default='emulator-5572',choices=['emulator-5572','emulator-5574'])
    cfg=parser.parse_args()
    device=cfg.serial
    expected='FataLab' if device.endswith('72') else 'FataArm'
    assert expected in adb('emu','avd','name').decode()
    for work in cfg.works:
        folder=Path('test-env')/cfg.run/work
        folder.mkdir(exist_ok=True,parents=True)
        note(cfg.phase,work)
        try:
            {'init':first_pass,'restart':restart_pass,'audio':audio}[cfg.phase](ALL.index(work))
        except Exception:
            if cfg.phase!='audio':frame('review')
            raise
        note('completed steps',cfg.phase,work)

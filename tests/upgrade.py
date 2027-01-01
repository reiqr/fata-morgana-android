"""Read the previous release's seven first-slot saves after installing the signed maintenance update.
Also exercise each updated toolbar by saving a different slot and reading it after advancing."""
import sys,time
from pathlib import Path
import acceptance as ui

def run(idx):
    work=ui.ALL[idx]
    original=Path('test-env/release')/work
    ui.folder=Path('test-env/upgrade')/work
    ui.folder.mkdir(exist_ok=True,parents=True)
    for name in ['checkpoint','advanced','settings-initial','settings-changed']:
        (ui.folder/(name+'.png')).write_bytes((original/(name+'.png')).read_bytes())
    ui.launch(idx, True)
    ui.load('upgrade')
    ui.settings(idx,True)
    a=ui.frame('new-before-back')
    ui.back()
    b=ui.frame('new-hidden')
    ui.back()
    c=ui.frame('new-visible')
    assert ui.diff(a,b)>140 and ui.diff(a,b)>ui.diff(a,c)*1.5
    ui.touch(ui.RAIL_X,179,1.9)
    ui.frame('open-save')
    ui.touch(308,150,1.1)
    ui.dialog('write')
    ui.touch(602,262,1.85)
    second=ui.frame('second')
    if ui.diff(ui.read('open-save'),second,(410,188,868,294))<350:raise RuntimeError('no second slot')
    ui.touch(179,432,1.85)
    ui.repeat(5);time.sleep(2.6)
    step=ui.frame('step')
    if ui.diff(a,step)<150:raise RuntimeError('no advance')
    ui.touch(ui.RAIL_X,223,1.8)
    ui.touch(306,150,.9)
    ui.dialog('restore')
    ui.touch(602,262,3)
    read=ui.frame('second-read')
    ui.note('second-slot step / restore',ui.diff(a,step),ui.diff(a,read))
    if ui.diff(a,read)>max(300,ui.diff(a,step)*.55):raise RuntimeError('second slot requires review')
    ui.exit_story()

if __name__=='__main__':
    ui.device='emulator-5572'
    assert b'FataLab' in ui.adb('emu','avd','name')
    assert 'versionName=1.0.2' in ui.shell('dumpsys package '+ui.APP)
    for work in sys.argv[1:]:
        ui.note(work)
        try:run(ui.ALL.index(work))
        except Exception:
            ui.frame('review')
            raise
        ui.note(work,'OK')

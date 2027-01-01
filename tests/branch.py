"""Natural branch checks with the collection's real touch long-press, starting at the saved checkpoint."""
from pathlib import Path
import sys,time,re
import acceptance as ui
def branch(work,choice):
    slot=ui.ALL.index(work)
    ui.folder=Path('test-env/release')/work
    ui.launch(slot,True)
    ui.load('again')
    time.sleep(1)
    # Stop at story choices without jumping the script or modifying saves.
    end=time.monotonic()+1250
    last=''; stopped=0
    try:
        ui.shell(f'input motionevent DOWN {round(ui.RAIL_X*1.6)} 654')
        while time.monotonic()<end:
            time.sleep(3)
            if ui.package()!=ui.pid:raise RuntimeError('activity closed')
            data=ui.logs(580)
            if '選択ライン' in data and re.search(r'scenario(?:FD)?\.ks : \[s\]',data,re.I):break
            if data==last:stopped+=1
            else:stopped=0
            if stopped>=5:raise RuntimeError('progress stopped '+data[-130:])
            last=data
        else:raise TimeoutError(work)
    finally:ui.shell(f'input motionevent UP {round(ui.RAIL_X*1.6)} 654')
    time.sleep(.8)
    ui.frame('branch')
    text=ui.logs(1200)
    tags=re.findall(r'\[button graphic="選択ライン" target=\*([^ ]+)',text)
    ui.note('choices',tags)
    assert len(tags)>choice
    y={'main':[202,225],'ninki':[205,227],'requiem':[180,203,224,246]}[work][choice]
    ui.touch(401,y,1.8)
    ui.await_log('jumped to : '+re.escape('*'+tags[choice]),10)
    time.sleep(2.7)
    ui.frame('selected')
    ui.note(work,'selected',tags[choice])
    ui.exit_story()
if __name__=='__main__':
    ui.device='emulator-5572'
    assert b'FataLab' in ui.adb('emu','avd','name')
    for work in sys.argv[1:]:
        assert work in ['main','ninki','requiem']
        try:branch(work,0)
        except Exception:
            ui.frame('branch-review')
            raise

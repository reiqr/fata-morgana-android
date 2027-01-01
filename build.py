"""Windows APK builder for Steam and locally prepared Chinese editions."""
import subprocess, os, zipfile, secrets, argparse, sys
from xp3 import TITLES
from sources import LABELS, cover, discover, files, select
from dependencies import BT, PLATFORM, UP, SDL, JAVA_SRC, ENGINE, prepare, sha
from pathlib import Path
HERE=Path(__file__).resolve().parent
OUT=Path('out')
def run(*args):
    subprocess.run(list(map(str,args)),check=True)
def compile_app(debug,bt,jar):
    (OUT/'classes').mkdir(parents=True,exist_ok=True)
    (OUT/'dex').mkdir(exist_ok=True)
    manifest=Path('AndroidManifest.xml').read_text('utf8')
    if debug: manifest=manifest.replace('<application ', '<application android:debuggable="true" ')
    (OUT/'AndroidManifest.xml').write_text(manifest,'utf8')
    run(bt/'aapt2.exe','compile','--dir','res','-o',OUT/'res.zip')
    run(bt/'aapt2.exe','link','-I',jar,'--manifest',OUT/'AndroidManifest.xml','-o',OUT/'base.apk',OUT/'res.zip')
    run('javac','-encoding','UTF-8','--release','8','-classpath',jar,
         '-d',OUT/'classes',*(SDL/JAVA_SRC).glob('*.java'),*Path('src').glob('*.java'))
    run('jar','cf',OUT/'classes.jar','-C',OUT/'classes','.')
    run(bt/'d8.bat','--min-api','28','--lib',jar,'--output',OUT/'dex',OUT/'classes.jar')

def write_games(z, selected, quick=False):
    z.writestr('assets/cover.jpg',cover(selected))
    written=set()
    for key,base in selected.items():
        index=[]
        for item in files(base):
            digest=sha(item)
            index.append('%s %d %s'%(digest,item.stat().st_size,item.relative_to(base).as_posix()))
            if digest in written or quick:continue
            z.write(item,'assets/pool/'+digest,zipfile.ZIP_STORED)
            written.add(digest)
        z.writestr('assets/'+key+'.lst','\n'.join(index)+'\n')
    return len(written)

def package(args,selected,sdk):
    bt=sdk/BT
    compile_app(args.debug,bt,sdk/PLATFORM/'android.jar')
    with zipfile.ZipFile(OUT/'base.apk','a',allowZip64=False) as z:
        z.write(OUT/'dex/classes.dex','classes.dex',zipfile.ZIP_DEFLATED)
        for abi in ENGINE:
            p=UP/('krkr2-2.1.0-android-'+abi+'.apk')
            with zipfile.ZipFile(p) as engine:
                for name in ('libkrkr2.so','libc++_shared.so','libomp.so'):
                    entry='lib/'+abi+'/'+name
                    z.writestr(entry,engine.read(entry),zipfile.ZIP_DEFLATED,compresslevel=2)
        z.write(UP/'source/LICENSE','assets/licenses/krkr2.txt')
        z.write(UP/'SDL-release-3.4.8/LICENSE.txt','assets/licenses/SDL.txt')
        z.write('krkr2-fata/LICENSE','assets/licenses/port.txt')
        for notice in (UP/'source/licenses').rglob('*'):
            if notice.is_file():
                z.write(notice,'assets/licenses/'+notice.relative_to(UP/'source/licenses').as_posix())
        z.write('support/patch.tjs','assets/patch.tjs')
        z.writestr('assets/Override2.tjs',b'\xff\xfe'+Path('support/Override2.tjs').read_text('utf8').encode('utf-16le'))
        # The Chinese editions create KAGWindow after Override2, so hook it in AfterInit2.
        touch=Path('krkr2-fata/tools/port/fata/Override2.tjs').read_text('utf-8-sig')
        touch+='\n'+Path('support/Controls.tjs').read_text('utf8')
        z.writestr('assets/AfterInit2.tjs',b'\xff\xfe'+touch.encode('utf-16le'))
        count=write_games(z,selected,args.quick)
    print('Pool entries',count,'APK size', (OUT/'base.apk').stat().st_size,flush=True)
    run(bt/'zipalign.exe','-f','4',OUT/'base.apk',OUT/'aligned.apk')
    sign=Path('signing')
    sign.mkdir(exist_ok=True)
    passwd=sign/'pass.local'
    key=sign/'collection.p12'
    if not key.exists():
        passwd.write_text(secrets.token_hex(24),'ascii')
        run('keytool','-genkeypair','-keystore',key,'-storepass:file',passwd,'-alias','morgana','-keyalg','RSA',
            '-keysize','3072','-validity','10000','-dname','CN=Local Morgana')
    target=OUT/('test.apk' if args.debug else 'collection.apk' if len(selected)==len(TITLES)
                else 'collection-'+'-'.join(selected)+'.apk')
    run(bt/'apksigner.bat','sign','--ks',key,'--ks-pass','file:'+str(passwd),'--v4-signing-enabled','false','--out',target, OUT/'aligned.apk')
    run(bt/'apksigner.bat','verify','--verbose',target)
    print(target,sha(target),flush=True)

def show(found,warnings):
    for warning in warnings:
        print("注意",warning)
    for i,key in enumerate(TITLES,1):
        if key in found:
            path,source=found[key]
            print(f"{i}  {LABELS[key]} [{key}]  {source}\n   {path}")
        else:
            print(f"-  {LABELS[key]} 未找到")

def choose(found):
    while True:
        raw=input("输入要打包的编号（例如 1 2），回车全选，D 添加目录，Q 退出 > ").strip()
        if raw.lower()=='q':
            return None
        if raw.lower()=='d':
            path=input("粘贴或拖入游戏、Steam 库或番外目录，回车打开目录选择器 > ").strip().strip('"')
            if not path:
                path=subprocess.check_output(['powershell.exe','-NoProfile','-STA','-Command',
                    'Add-Type -AssemblyName System.Windows.Forms; '
                    '$d=New-Object System.Windows.Forms.FolderBrowserDialog; $d.ShowNewFolderButton=$false; '
                    'if($d.ShowDialog() -eq "OK"){[Console]::OutputEncoding=[Text.Encoding]::UTF8; '
                    '[Console]::Write($d.SelectedPath)}']).decode('utf-8-sig')
            if path:
                extra,warnings=discover([Path(path)])
                found.update(extra)
                show(found,warnings)
            continue
        try:
            numbers=raw.replace('，',' ').replace(',',' ').split()
            lookup={str(i):k for i,k in enumerate(TITLES,1)}
            return select(found,[lookup[n] for n in numbers])
        except (KeyError,ValueError) as error:
            print("请选择已识别的编号",error)

def main():
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--wizard',action='store_true',help='交互选择与确认构建')
    mode.add_argument('--prepare',action='store_true',help='仅准备并校验依赖')
    mode.add_argument('--check',action='store_true',help='离线检查，不下载、不构建')
    parser.add_argument('--source',action='append',type=Path,help='指定 Steam 或资源目录，可多次指定')
    parser.add_argument('--debug',action='store_true')
    parser.add_argument('--only',nargs='+',choices=TITLES)
    parser.add_argument('--quick',action='store_true')
    args=parser.parse_args()
    if args.quick and not args.debug:parser.error('--quick requires --debug')
    if args.wizard and args.only:parser.error('--wizard 与 --only 不能同时使用')
    roots=[p.resolve() for p in args.source or []]
    os.chdir(HERE)
    if args.prepare:
        prepare(True)
        return
    found,warnings=discover(roots)
    show(found,warnings)
    if args.wizard:
        selected=choose(found)
        if not selected:return
    else:
        selected=select(found,args.only or (None if args.check else TITLES))
    print('已选', '、'.join(LABELS[k] for k in selected))
    if not cover(selected).startswith(b'\xff\xd8'):
        raise ValueError("选集封面读取失败")
    if Path('signing/collection.p12').exists()!=Path('signing/pass.local').exists():
        raise ValueError("签名文件不完整，请恢复原签名和口令")
    sdk=prepare(args.wizard)
    if args.check:
        print("离线检查通过，未编译。")
        return
    if args.wizard and input("现在开始编译 APK？[y/N] ").lower()!='y':
        print("未编译。")
        return
    package(args,selected,sdk)

if __name__=='__main__':
    try:
        main()
    except (OSError, ValueError, EOFError, zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
        sys.exit(f"操作停止 · {exc}")

"""Standalone APK builder. Run from this directory using the installed Windows Android SDK."""
import subprocess, os, zipfile, hashlib, secrets, argparse
from xp3 import TITLES, ROOT, archives
from pathlib import Path
HERE=Path(__file__).resolve().parent
os.chdir(HERE)
SDK=Path(os.environ['ANDROID_HOME'])
BT=SDK/'build-tools/34.0.0'
JAR=SDK/'platforms/android-34/android.jar'
UP=Path('upstream')
OUT=Path('out')
SDL=UP/'SDL-release-3.4.8/android-project/app/src/main/java/org/libsdl/app'
def run(*args):
    subprocess.run(list(map(str,args)),check=True)
def sha(f):
    with f.open('rb') as s: return hashlib.file_digest(s,'sha256').hexdigest()
def compile_app(debug):
    (OUT/'classes').mkdir(parents=True,exist_ok=True)
    (OUT/'dex').mkdir(exist_ok=True)
    manifest=Path('AndroidManifest.xml').read_text('utf8')
    if debug: manifest=manifest.replace('<application ', '<application android:debuggable="true" ')
    (OUT/'AndroidManifest.xml').write_text(manifest,'utf8')
    run(BT/'aapt2.exe','compile','--dir','res','-o',OUT/'res.zip')
    run(BT/'aapt2.exe','link','-I',JAR,'--manifest',OUT/'AndroidManifest.xml','-o',OUT/'base.apk',OUT/'res.zip')
    run('javac','-encoding','UTF-8','--release','8','-classpath',JAR,
         '-d',OUT/'classes',*SDL.glob('*.java'),*Path('src').glob('*.java'))
    run('jar','cf',OUT/'classes.jar','-C',OUT/'classes','.')
    run(BT/'d8.bat','--min-api','28','--lib',JAR,'--output',OUT/'dex',OUT/'classes.jar')
def package(args):
    compile_app(args.debug)
    with zipfile.ZipFile(OUT/'base.apk','a',allowZip64=False) as z:
        z.write(OUT/'dex/classes.dex','classes.dex',zipfile.ZIP_DEFLATED)
        hashes={name:expected for expected,name in (l.split() for l in (UP/'SHA256SUMS.txt').read_text().splitlines())}
        for abi in ('arm64-v8a','x86_64'):
            p=UP/('krkr2-2.1.0-android-'+abi+'.apk')
            assert sha(p)==hashes[p.name]
            with zipfile.ZipFile(p) as engine:
                for name in ('libkrkr2.so','libc++_shared.so','libomp.so'):
                    entry='lib/'+abi+'/'+name
                    z.writestr(entry,engine.read(entry),zipfile.ZIP_DEFLATED,compresslevel=2)
        z.writestr('assets/cover.jpg',archives('main')[1].read('bgimage/オープニング.jpg'))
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
        # A unique blob is stored only once. Original paths are kept inside each game's private directory.
        written=set()
        for key,subdir in TITLES.items():
            base=ROOT/subdir
            index=[]
            for item in [base/'data.xp3',base/'data_zh.xp3',*sorted((base/'fonts').iterdir())]:
                digest=sha(item)
                index.append('%s %d %s'%(digest,item.stat().st_size,item.relative_to(base).as_posix()))
                if digest in written or args.quick or (args.only and key not in args.only):continue
                z.write(item,'assets/pool/'+digest,zipfile.ZIP_STORED)
                written.add(digest)
            z.writestr('assets/'+key+'.lst','\n'.join(index)+'\n')
    print('Pool entries',len(written),'APK size', (OUT/'base.apk').stat().st_size,flush=True)
    run(BT/'zipalign.exe','-f','4',OUT/'base.apk',OUT/'aligned.apk')
    sign=Path('signing')
    sign.mkdir(exist_ok=True)
    passwd=sign/'pass.local'
    key=sign/'collection.p12'
    if not key.exists():
        passwd.write_text(secrets.token_hex(24),'ascii')
        run('keytool','-genkeypair','-keystore',key,'-storepass:file',passwd,'-alias','morgana','-keyalg','RSA',
            '-keysize','3072','-validity','10000','-dname','CN=Local Morgana')
    target=OUT/('test.apk' if args.debug else 'collection.apk')
    run(BT/'apksigner.bat','sign','--ks',key,'--ks-pass','file:'+str(passwd),'--v4-signing-enabled','false','--out',target, OUT/'aligned.apk')
    run(BT/'apksigner.bat','verify','--verbose',target)
    print(target,sha(target),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--debug',action='store_true')
    parser.add_argument('--only',nargs='+',choices=TITLES)
    parser.add_argument('--quick',action='store_true')
    args=parser.parse_args()
    if (args.only or args.quick) and not args.debug:parser.error('partial builds are for debugging only')
    package(args)

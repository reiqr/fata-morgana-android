"""Check every work in the signed, self-contained APK against the local originals."""
from pathlib import Path
import zipfile,hashlib,sys,argparse,os
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from xp3 import TITLES
from sources import discover,files,select,cover
def sha(stream):
    with stream:return hashlib.file_digest(stream,'sha256').hexdigest()
parser=argparse.ArgumentParser()
parser.add_argument("apk",type=Path)
parser.add_argument("--source",type=Path,action="append")
parser.add_argument("--only",nargs="+",choices=TITLES)
args=parser.parse_args()
apk=args.apk.resolve()
found,warnings=discover(args.source)
for warning in warnings:print(warning)
selected=select(found,args.only or TITLES)
os.chdir(Path(__file__).resolve().parents[1])
print(apk,apk.stat().st_size,sha(apk.open('rb')))
with zipfile.ZipFile(apk) as z:
    names=z.namelist()
    assert len(names)==len(set(names))
    assert not any(n.endswith(('.exe','.dll','.ksd','.p12','.pass','.keystore','.vmdk'))or 'savedata/' in n for n in names)
    pool={name.split('/')[-1]:sha(z.open(name)) for name in names if name.startswith('assets/pool/')}
    assert all(digest==name for name,digest in pool.items())
    used=set()
    total=0
    assert {n for n in names if n.endswith('.lst')}=={f'assets/{k}.lst' for k in selected}
    assert z.read('assets/cover.jpg')==cover(selected)
    for key,source in selected.items():
        assets={line.split(' ',2)[2]:line.split(' ')[:2] for line in z.read('assets/'+key+'.lst').decode('utf8').splitlines()}
        required={f.relative_to(source).as_posix() for f in files(source)}
        assert set(assets)==required
        for path,(digest,size) in assets.items():
            assert pool[digest]==sha((source/path).open('rb')) and int(size)==(source/path).stat().st_size,path
            used.add(digest)
            total+=int(size)
        print(key,len(assets),'checked')
    assert used==set(pool)
    print('All resources:',total,'unique blobs',len(used),'bytes',sum(z.getinfo('assets/pool/'+i).file_size for i in used))
    for abi in ['arm64-v8a','x86_64']:
        with zipfile.ZipFile(Path('upstream')/('krkr2-2.1.0-android-'+abi+'.apk')) as upstream:
            for lib in ['libkrkr2.so','libomp.so','libc++_shared.so']:
                name='lib/'+abi+'/'+lib
                assert sha(z.open(name))==sha(upstream.open(name)),name
        print(abi,'native libraries checked')
    for name in names:
        if not name.startswith('assets/pool/'):z.read(name)
    print('CRC OK')

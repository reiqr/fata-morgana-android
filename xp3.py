"""Read the local, standard XP3 archives without writing to them."""
from pathlib import Path
from struct import unpack_from
import zlib
ROOT = Path(__file__).resolve().parent.parent / 'Android资源'
TITLES = dict(main='main', requiem='requiem', **{x.lower():'extras/'+x for x in ('Ninki','Ninki2','Oyabake1','Oyabake2','Vegetable')})

def chunks(data):
    pos = 0
    while pos < len(data):
        tag, size = unpack_from('<4sQ',data,pos)
        pos += 12
        if size > len(data)-pos:
            raise ValueError("XP3 索引不完整")
        yield tag, data[pos:pos+size]
        pos += size

class Archive:
    def __init__(self, path):
        self.path = path
        self.index = {}
        with path.open('rb') as fp:
            if fp.read(11) != bytes.fromhex('5850330d0a200a1a8b6701'):
                raise ValueError(f"{path.name} 不是标准 XP3 文件")
            offsets = set()
            while True:
                offset, = unpack_from('<Q',fp.read(8))
                if offset in offsets:
                    raise ValueError("XP3 索引循环")
                offsets.add(offset)
                fp.seek(offset)
                flags, size = unpack_from('<BQ',fp.read(9))
                if size > path.stat().st_size - fp.tell():
                    raise ValueError("XP3 索引越界")
                if flags & 1:
                    length, = unpack_from('<Q',fp.read(8))
                    index = zlib.decompress(fp.read(size))
                    if len(index) != length:
                        raise ValueError("XP3 索引长度异常")
                else:
                    index = fp.read(size)
                for tag,data in chunks(index):
                    if tag != b'File': continue
                    chunk = dict(chunks(data))
                    info = chunk[b'info']
                    name = info[22:22+2*unpack_from('<H',info,20)[0]].decode('utf-16le')
                    self.index[name.lower()] = (name,chunk[b'segm'])
                if not (flags & 128):break
    def read(self, name):
        seg = self.index[name.lower()][1]
        parts = []
        with self.path.open('rb') as fp:
            for i in range(0,len(seg),28):
                flags,offset,size,packed = unpack_from('<IQQQ',seg,i)
                fp.seek(offset)
                block = fp.read(packed)
                if flags & 1: block = zlib.decompress(block)
                if len(block) != size:
                    raise ValueError(f"XP3 资源不完整 {name}")
                parts.append(block)
        return b''.join(parts)
    def text(self, name):
        data = self.read(name)
        if data.startswith(b'\xff\xfe'):return data.decode('utf-16')
        try:return data.decode('utf-8-sig')
        except UnicodeError:return data.decode('cp932')

def archives(title):
    return [Archive(ROOT / TITLES[title] / n) for n in ('data.xp3','data_zh.xp3')]
if __name__ == '__main__':
    import sys, re
    for key in (TITLES if sys.argv[1]=='all' else sys.argv[1].split(',')):
        for arc in archives(key):
            for name in arc.index:
                if not re.search(sys.argv[2],name,re.I): continue
                print(key,arc.path.name,name)
                if len(sys.argv)>3:
                    for i,line in enumerate(arc.text(name).splitlines(),1):
                        if re.search(sys.argv[3],line,re.I):print(' ',i,line.strip()[:190])

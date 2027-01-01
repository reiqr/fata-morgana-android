"""Offline tests. No Android compiler, downloaded binaries or game copy required."""
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build
import dependencies
import sources


class ImportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.apps = self.base / '游戏库 A' / 'steamapps'
        self.apps.mkdir(parents=True)
        self.steam = self.base / 'Steam'
        (self.steam / 'steamapps').mkdir(parents=True)
        library = str(self.apps.parent).replace('\\', '\\\\')
        (self.steam / 'steamapps/libraryfolders.vdf').write_text(
            '"libraryfolders"\n{\n "1"\n {\n "path" "' + library + '"\n }\n}', 'utf8')

    def manifest(self, appid, folder, declared=None):
        (self.apps / f'appmanifest_{appid}.acf').write_text(
            f'"AppState"\n{{\n "appid" "{declared or appid}"\n "installdir" "{folder}"\n'
            ' "buildid" "123"\n}', 'utf8')

    def test_multiple_libraries_and_language(self):
        self.manifest('303310', '本篇 Original')
        self.manifest('804700', 'A Requiem')
        self.manifest('999', 'Another game')
        with patch.object(sources, 'identify', side_effect=['main', 'requiem']) as check:
            found, warnings = sources.discover([self.steam])
        self.assertEqual(warnings, [])
        self.assertEqual(check.call_count, 2)
        self.assertEqual(found['main'][0], self.apps / 'common/本篇 Original')
        self.assertIn('804700', found['requiem'][1])
        self.assertEqual(sources.select(found, ['requiem']), {'requiem': self.apps / 'common/A Requiem'})

    def test_reject_wrong_app_and_path(self):
        self.manifest('303310', '../other')
        self.manifest('804700', 'FD', '303310')
        with patch.object(sources, 'identify') as check:
            found, warnings = sources.discover([self.apps])
        check.assert_not_called()
        self.assertEqual(len(warnings), 2)
        self.assertFalse(found)

    def test_wrong_work_never_fills_requested_slot(self):
        self.manifest('303310', 'FD')
        with patch.object(sources, 'identify', return_value='requiem'):
            found, warnings = sources.discover([self.steam])
        self.assertTrue(warnings)
        with self.assertRaisesRegex(ValueError, '本篇'):
            sources.select(found, ['main'])

    def test_missing_zh_and_invalid_archive(self):
        (self.base / 'data.xp3').write_bytes(b'invalid')
        self.assertIn('data_zh.xp3', sources.discover([self.base])[1][0])
        (self.base / 'data_zh.xp3').write_bytes(b'invalid')
        (self.base / 'fonts').mkdir()
        (self.base / 'fonts/NotoSansCJKsc-Medium.ttf').write_bytes(b'dummy')
        self.assertIn('标准 XP3', sources.discover([self.base])[1][0])

    def test_subset_no_main_no_unrelated_files(self):
        selected = {}
        for k in ('requiem', 'vegetable'):
            d = self.base / k
            selected[k] = d
            (d / 'fonts').mkdir(parents=True)
            for f in ['data.xp3', 'data_zh.xp3', 'fonts/f.ttf', 'fonts/save.ksd', 'fonts/test.exe']:
                (d / f).write_bytes((f if 'fonts' in f else k+f).encode())
        with patch.object(build, 'cover', return_value=b'cover'):
            with zipfile.ZipFile(io.BytesIO(), 'w') as z:
                self.assertEqual(build.write_games(z, selected), 5)
                self.assertEqual({n for n in z.namelist() if n.endswith('.lst')},
                                 {'assets/requiem.lst', 'assets/vegetable.lst'})
                self.assertEqual(len(z.read('assets/requiem.lst').splitlines()), 3)

    def test_refuse_wrong_download_and_unsafe_archive(self):
        archive = self.base / 'archive.zip'
        with patch.object(dependencies, 'urlopen', return_value=io.BytesIO(b'wrong')):
            with self.assertRaisesRegex(ValueError, '校验失败'):
                dependencies.download('https://example.invalid/test', archive, '0'*64)
        with zipfile.ZipFile(archive, 'w') as z:
            z.writestr('project/../escape', b'bad')
        with self.assertRaisesRegex(ValueError, '无效路径'):
            dependencies.unpack(archive, self.base / 'stage')
        self.assertFalse((self.base / 'escape').exists())

    def test_cancel_before_build(self):
        with patch.object(build, 'discover', return_value=({'requiem': (self.base, 'Steam')}, [])), \
                patch.object(build, 'prepare', return_value=self.base), \
                patch.object(build, 'cover', return_value=b'\xff\xd8'), \
                patch.object(build, 'package') as package, \
                patch.object(sys, 'argv', ['build.py', '--wizard']), \
                patch('builtins.input', side_effect=['2', 'n']):
            build.main()
        package.assert_not_called()


if __name__ == '__main__':
    unittest.main()

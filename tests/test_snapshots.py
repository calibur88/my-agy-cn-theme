import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import manage
import upstream
from release import is_tool_file


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.files = {'example.txt':b'original\n','LICENSE':b'MIT\n'}
        self.original = self.root/'original.zip'
        with zipfile.ZipFile(self.original,'w') as z:
            for name,data in self.files.items():z.writestr('upstream/'+name,data)
            z.writestr('upstream/.git/config',b'private cache')
            z.writestr('upstream/nested/.git/objects/test',b'cache')
        info = {'repository':'example/source','commit':'a'*40,
                'archiveSha256':hashlib.sha256(self.original.read_bytes()).hexdigest(),
                'sourceTreeSha256':upstream.tree_hash(self.files)}
        self.lock = {'theme':info}

    def snapshot(self):
        return upstream.snapshot('theme',self.root/'work',self.lock,self.root/'out',{'theme':self.original})

    def test_pristine_snapshot_is_deterministic_and_git_free(self):
        path=self.snapshot()
        first=path.read_bytes()
        self.snapshot()
        self.assertEqual(first,path.read_bytes())
        with zipfile.ZipFile(path) as z:
            self.assertFalse(any('.git' in Path(name).parts for name in z.namelist()))
        self.assertEqual(upstream.verified_source(path,'theme',self.lock),self.files)

    def rewrite(self, changes):
        path=self.snapshot()
        with zipfile.ZipFile(path) as z:contents={name:z.read(name) for name in z.namelist()}
        for name,data in changes(contents).items():contents[name]=data
        with zipfile.ZipFile(path,'w') as z:
            for name,data in contents.items():z.writestr(name,data)
        return path

    def test_modified_source_rejected_even_with_plausible_metadata(self):
        path=self.rewrite(lambda files:{next(name for name in files if name.endswith('/example.txt')):b'tampered\n'})
        with self.assertRaisesRegex(ValueError,'Source tree'):upstream.verified_source(path,'theme',self.lock)

    def test_wrong_commit_rejected(self):
        def change(files):
            name=next(n for n in files if n.endswith('/'+upstream.METADATA))
            value=json.loads(files[name]);value['commit']='f'*40
            return {name:json.dumps(value).encode()}
        with self.assertRaisesRegex(ValueError,'metadata'):upstream.verified_source(self.rewrite(change),'theme',self.lock)

    def test_unsafe_paths_and_duplicates_rejected(self):
        for name in ['source/../outside.txt','/absolute.txt','source/C:/drive.txt','source\\file.txt']:
            with self.subTest(name=name):
                path=self.root/'bad.zip'
                with zipfile.ZipFile(path,'w') as z:
                    entry=zipfile.ZipInfo('placeholder')
                    entry.filename=name
                    z.writestr(entry,b'bad')
                with self.assertRaises(ValueError):upstream.read_archive(path)
        path=self.root/'duplicate.zip'
        with zipfile.ZipFile(path,'w') as z:
            z.writestr('source/./example.txt',b'first')
            z.writestr('source/example.txt',b'second')
        with self.assertRaisesRegex(ValueError,'Duplicate'):upstream.read_archive(path)

    def test_original_archive_requires_the_locked_download_hash(self):
        self.lock['theme']['archiveSha256']='0'*64
        with self.assertRaisesRegex(ValueError,'checksum'):upstream.verified_source(self.original,'theme',self.lock)

    def test_offline_snapshot_is_accepted_without_download(self):
        path = self.snapshot()
        with mock.patch('urllib.request.urlretrieve',side_effect=AssertionError('Network forbidden')):
            archives = upstream.local_archives([path],upstream.KINDS,self.lock)
            _, files = upstream.source_archive('theme',self.root/'work',self.lock,archives)
            self.assertEqual(files,self.files)

    def test_duplicate_local_inputs_rejected(self):
        path = self.snapshot()
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            upstream.local_archives([path,path],upstream.KINDS,self.lock)

    def test_offline_appearance_requires_exact_bundled_modules(self):
        source = self.root/'appearance-source'
        source.mkdir()
        data = b'export const THEMES = {};'
        self.lock['appearance'] = dict(repository='example/suite',commit='a'*40,directory='src',
            files={'themes.mjs':dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())})
        with mock.patch.multiple(manage, ROOT=self.root, WORK=self.root/'work', LOCK=self.lock), \
                mock.patch('urllib.request.urlopen',side_effect=AssertionError('Network forbidden')):
            with self.assertRaisesRegex(ValueError, 'Missing appearance-source'):
                manage.appearance_source(offline=True)
            module = source/'themes.mjs'
            module.write_bytes(data)
            self.assertEqual(manage.appearance_source(offline=True), source)
            module.write_bytes(data.replace(b'{}', b'[]'))
            with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
                manage.appearance_source(offline=True)


    def test_clean_preserves_local_ledger(self):
        work = self.root/'.work'
        (work/'theme').mkdir(parents=True)
        (work/'ledger.md').write_text('local')
        (work/'theme.zip').write_bytes(b'zip')
        with mock.patch.multiple(manage, ROOT=self.root, WORK=work):
            manage.clean()
        self.assertEqual(list(work.iterdir()), [work/'ledger.md'])

    def test_defaults_preserve_appearance_and_optional_modules(self):
        path = self.root/'config.json'
        path.write_text(json.dumps({'appearancePrefs':{'appearance':'ink-wash'},
            'modules':{'usageAnalytics':True, 'i18n':True, 'promptSuggestions':True}}))
        manage.apply_theme_defaults(path)
        config = json.loads(path.read_text())
        self.assertEqual(config['appearancePrefs']['appearance'], 'ink-wash')
        self.assertTrue(config['modules']['usageAnalytics'])
        self.assertFalse(config['modules']['i18n'] or config['modules']['promptSuggestions'])

    def test_tool_bundle_only_accepts_theme_files(self):
        self.assertFalse(is_tool_file('localization',Path('localize.js')))
        self.assertTrue(is_tool_file('theme',Path('install.mjs')))
        self.assertFalse(is_tool_file('theme',Path('.git/config')))

    def test_native_language_requires_no_translation_source(self):
        self.assertEqual(upstream.KINDS, ('theme',))
        self.assertEqual(set(manage.LOCK), {'theme','appearance','targetClient'})
        with self.assertRaisesRegex(ValueError, 'Unsupported upstream'):
            manage.prepare('localization')


if __name__ == '__main__':unittest.main()

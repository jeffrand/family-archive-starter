"""Tests for the tools, run on a temporary copy of the example family.

    python3 -m unittest discover -s tests
"""
import json, os, re, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASIDE = os.path.join(ROOT, 'examples', 'alder-family')
PARTS = ('data', 'people', 'families', 'sources', 'questions', 'proofs', 'articles', 'media', 'log',
         'archive.yaml', 'RESEARCH_QUEUE.md', 'RECORDS_REQUESTS.md')


class ToolsTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        example = ASIDE if os.path.isdir(ASIDE) else ROOT
        for part in PARTS:
            src = os.path.join(example, part)
            if os.path.isdir(src):
                shutil.copytree(src, os.path.join(self.dir, part))
            elif os.path.exists(src):
                shutil.copy(src, self.dir)
        for part in ('tools', 'templates'):
            shutil.copytree(os.path.join(ROOT, part), os.path.join(self.dir, part))

    def run_tool(self, *args, ok=True):
        r = subprocess.run([sys.executable, 'tools/' + args[0], *args[1:]], cwd=self.dir, capture_output=True, text=True)
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        else:
            self.assertNotEqual(r.returncode, 0, r.stdout)
        return r.stdout + r.stderr

    def edit(self, path, old, new):
        path = os.path.join(self.dir, path)
        with open(path, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn(old, text)
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(text.replace(old, new))

    def site(self, *args):
        """Build the website and return (all its text, its file names)."""
        self.run_tool('build_site.py', '--website', *args)
        text, names = '', []
        for folder, _, files in os.walk(os.path.join(self.dir, 'dist')):
            for f in files:
                names.append(f)
                if f == 'index.html' or os.path.basename(folder) == 'data':
                    with open(os.path.join(folder, f), encoding='utf-8') as fh:
                        text += fh.read()
        return text, names

    def test_example_is_clean(self):
        self.assertIn('0 errors', self.run_tool('check_archive.py'))

    def test_checker_catches_mistakes(self):
        self.edit('data/families/F0001.yaml', 'P0001', 'P0999')
        self.assertIn('person that does not exist', self.run_tool('check_archive.py', ok=False))

    def test_checker_catches_social_security_numbers(self):
        self.edit('people/P0008-henry-alder.md', 'cloth dresser', 'cloth dresser, 123-' + '45-6789')
        self.assertIn('Social Security', self.run_tool('check_archive.py', ok=False))

    def test_hide_leaves_out_living_people(self):
        text, _ = self.site('--living', 'hide')
        for word in ('Nora', 'Daniel', 'Peter', 'June Alder', '1986', '1955-02-11', 'landscape'):
            self.assertNotIn(word, text)
        self.assertIn('Henry Alder', text)
        self.assertIn('20 June 1981', text)           # a month is not a living person's first name

    def test_hide_is_the_default(self):
        text, _ = self.site()
        self.assertNotIn('Nora', text)

    def test_hide_refuses_to_write_a_page_that_still_names_someone(self):
        shutil.copy(os.path.join(self.dir, 'media/photos/P0008-henry-alder-portrait.png'),
                    os.path.join(self.dir, 'media/photos/P0008-with-nora-alder.png'))
        self.assertIn('still be named', self.run_tool('build_site.py', '--website', ok=False))
        self.assertFalse(os.path.exists(os.path.join(self.dir, 'dist', 'index.html')))

    def test_hide_leaves_out_photos_of_living_people(self):
        for name in ('P0001-at-work.png', 'F0001-wedding.png'):
            shutil.copy(os.path.join(self.dir, 'media/photos/P0008-henry-alder-portrait.png'),
                        os.path.join(self.dir, 'media/photos', name))
        _, names = self.site('--living', 'hide')
        self.assertIn('P0008-henry-alder-portrait.png', names)
        self.assertNotIn('P0001-at-work.png', names)
        self.assertNotIn('F0001-wedding.png', names)

    def test_limited_keeps_people_but_not_birth_dates(self):
        text, _ = self.site('--living', 'limited')
        self.assertIn('Nora Alder', text)
        self.assertNotIn('1986-08-19', text)
        self.assertNotIn('1955-02-11', text)

    def test_full_shows_everything(self):
        text, _ = self.site('--living', 'full')
        self.assertIn('1986-08-19', text)

    def test_page_data_is_valid(self):
        self.run_tool('build_site.py')
        with open(os.path.join(self.dir, 'site', 'index.html'), encoding='utf-8') as fh:
            data = json.loads(re.search(r'^const DATA = (.*);$', fh.read(), re.M).group(1))
        self.assertEqual(data['people']['P0001']['parents'], ['P0002', 'P0003'])
        self.assertIn('1894-03-14', data['people']['P0008']['birth'])

    def test_names_link_to_people(self):
        self.assertIn('#/person/P0009\\">Margaret Doyle', self.site()[0])

    def test_exports(self):
        self.run_tool('export.py')
        with open(os.path.join(self.dir, 'exports', 'family.ged'), encoding='utf-8') as fh:
            ged = fh.read()
        self.assertIn('Henry /Alder/', ged)
        self.assertIn('Living person.', ged)

    def test_start_fresh(self):
        self.run_tool('start_fresh.py', 'Zoë', "O'Neil", 'F', '--living', '--site-name', "O'Neil & Kin")
        self.assertEqual([f for f in os.listdir(os.path.join(self.dir, 'data/people')) if f.endswith('.yaml')], ['P0001.yaml'])
        self.assertTrue(os.path.exists(os.path.join(self.dir, 'people/P0001-zoe-o-neil.md')))
        self.assertTrue(os.path.exists(os.path.join(self.dir, 'examples/alder-family/data/people/P0008.yaml')))
        self.run_tool('newperson.py', 'new', 'sam-o-neil', 'Sam', "O'Neil", 'M', '--spouse-in', 'F0001')
        self.run_tool('newperson.py', 'new', 'ann-o-neil', 'Ann', "O'Neil", 'F', '--child-of', 'F0001')
        self.run_tool('check_archive.py')
        self.run_tool('build_site.py', '--website')
        text, _ = self.site()
        self.assertNotIn('Ann O', text)               # neither --living nor --deceased: kept off the website
        self.assertIn('already been put aside', self.run_tool('start_fresh.py', 'A', 'B', 'F', ok=False))

    def test_start_fresh_keeps_your_own_records(self):
        self.run_tool('newperson.py', 'new', 'my-aunt', 'My', 'Aunt', 'F')
        self.assertIn('nothing was changed', self.run_tool('start_fresh.py', 'A', 'B', 'F', ok=False))
        self.assertTrue(os.path.exists(os.path.join(self.dir, 'data/people/P0008.yaml')))


if __name__ == '__main__':
    unittest.main()

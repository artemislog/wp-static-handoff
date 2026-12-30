from build import compile_site
from pathlib import Path
import unittest,json
class Migration(unittest.TestCase):
    def setUp(self):
        self.rows=json.loads(Path('content/pages.json').read_text('utf8'))
    def run_build(self):
        return compile_site(self.rows,'https://example.org')
    def test_sample(self):
        files=self.run_build()
        self.assertIn('&lt; &gt; &amp;',files['public/first/index.html'])
        self.assertIn('"42": "/first/"',files['public/ids.js'])
        config=json.loads(files['firebase.json'])['hosting']
        self.assertEqual(config['redirects'][0]['type'],301)
        self.assertIn('noindex',files['firebase.json'])
    def test_bad_paths(self):
        for path in ['/../','//host/','/a?b/','/__/','/']:
            self.rows[1]['path']=path
            with self.assertRaises(ValueError):self.run_build()
    def test_missing(self):
        self.rows[0]['links'][0][1]='/missing/'
        with self.assertRaises(ValueError):self.run_build()
    def test_duplicate(self):
        self.rows.append(dict(self.rows[1],path='/other/'))
        with self.assertRaises(ValueError):self.run_build()
    def test_cycle(self):
        self.rows[1]['old']=['/']
        with self.assertRaises(ValueError):self.run_build()

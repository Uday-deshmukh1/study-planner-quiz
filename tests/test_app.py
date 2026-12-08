import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import app
import project

class ProjectTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = app.connect(Path(self.temp.name) / 'test.sqlite3')

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def test_unknown_action(self):
        with self.assertRaises(ValueError):
            project.action(self.db, {'action': 'unsupported'})

    def test_session_toggle(self):
        project.action(self.db, {'action': 'session', 'topic': 'SQL', 'scheduled': '2027-01-02', 'minutes': 30})
        project.action(self.db, {'action': 'toggle', 'id': 1})
        self.assertEqual(project.state(self.db)['sessions'][0]['done'], 1)

    def question(self):
        project.action(self.db, {'action': 'question', 'subject': 'SQL', 'prompt': 'Which key identifies a row?', 'a': 'Primary', 'b': 'Foreign', 'c': 'Sort', 'd': 'Cache', 'correct': 'A'})

    def test_answer_and_history(self):
        self.question()
        result = project.action(self.db, {'action': 'answer', 'id': 1, 'choice': 'A'})
        self.assertTrue(result['correct'])
        self.assertEqual(project.state(self.db)['attempts'][0]['correct'], 1)
        self.assertNotIn('correct', project.state(self.db)['questions'][0])

    def test_bad_choice_does_not_record(self):
        self.question()
        with self.assertRaises(ValueError):
            project.action(self.db, {'action': 'answer', 'id': 1, 'choice': 'Z'})
        self.assertEqual(project.state(self.db)['attempts'], [])

class HTTPTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.server = app.create_server(Path(self.temp.name) / 'http.sqlite3')
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.temp.cleanup()

    def test_home_and_state(self):
        with urlopen(self.url) as response:
            self.assertIn(b'<!doctype html>', response.read())
            self.assertIn("frame-ancestors 'none'", response.headers['Content-Security-Policy'])
        with urlopen(self.url + '/api/state') as response:
            self.assertTrue(json.load(response)['token'])

    def test_external_origin_rejected(self):
        request = Request(self.url + '/api/state', headers={'Origin': 'https://example.com'})
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 403)

    def test_mutation_requires_token(self):
        request = Request(self.url + '/api/action', data=b'{}', headers={'Content-Type': 'application/json'})
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 403)

    def test_malformed_json_returns_400(self):
        with urlopen(self.url + '/api/state') as response:
            token = json.load(response)['token']
        request = Request(self.url + '/api/action', data=b'{bad', headers={'Content-Type': 'application/json', 'X-App-Token': token})
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 400)
if __name__ == '__main__':
    unittest.main()

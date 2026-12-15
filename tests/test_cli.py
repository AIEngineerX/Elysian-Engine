import copy
import hashlib
import shutil
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Journey(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path(tempfile.gettempdir()).resolve())
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.brief = json.loads((ROOT / 'examples/brief.json').read_text())

    def run_cli(self, command='inspect', brief=None, output=None):
        source = self.base / 'brief.json'
        source.write_text(json.dumps(self.brief if brief is None else brief))
        argv = [sys.executable, str(ROOT / 'elysian_engine.py'), command, str(source)]
        if output is not None:
            argv += ['--output', str(output)]
        return subprocess.run(argv, capture_output=True, text=True)

    def test_shots_remain_positive_after_rounding(self):
        for mode, duration in [('SCENE', 0.001), ('SCENE', 0.002), ('MINI', 0.0001)]:
            with self.subTest(mode=mode, duration=duration):
                result = self.run_cli(brief=dict(self.brief, mode=mode, duration_seconds=duration))
                self.assertEqual(result.returncode, 2)
                self.assertIn('duration_seconds', result.stderr)
        data = json.loads(self.run_cli(brief=dict(self.brief, mode='SCENE', duration_seconds=0.003)).stdout)
        self.assertEqual([(s['start_seconds'], s['end_seconds']) for s in data['shots']],
                         [(0, 0.001), (0.001, 0.002), (0.002, 0.003)])
        self.assertIn('0.001-0.002s action', data['prompt'])

    def test_mode_specific_direction(self):
        for mode, direction in [('MINI', 'single continuous action'), ('SCENE', '1.333-2.667s action'),
                                ('BUMPER', 'end on a clear hold')]:
            data = json.loads(self.run_cli(brief=dict(self.brief, mode=mode)).stdout)
            self.assertIn(direction, data['prompt'])

    def test_preflight_reports_setup(self):
        report = json.loads(self.run_cli('preflight').stdout)
        self.assertIn('model', report['setup_required'])
        self.assertIn('mode', report['setup_required'])
        self.assertNotIn('prompt', report)

    def test_still_reference_roles(self):
        self.brief = json.loads((ROOT / 'examples/still.json').read_text())
        for role in ('finish', 'scene'):
            self.brief['references'].append(dict(id=role, role=role, reviewed=True, source=role+'.png'))
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertIn('Image 2: finish', data['prompt'])
        self.assertIn('Image 3: scene', data['prompt'])
        self.assertNotIn('motion', data)
        self.assertNotIn('end_seconds', data['shots'][0])
        self.brief['mode'] = 'MINI'
        self.assertEqual(self.run_cli().returncode, 2)

    def test_journey(self):
        self.assertEqual(self.run_cli().returncode, 0)
        check = self.run_cli('preflight')
        self.assertEqual(check.returncode, 0, check.stderr)
        self.assertFalse(json.loads(check.stdout)['ready_for_submission'])
        out = self.base / 'bundle'
        result = self.run_cli('compile', output=out)
        self.assertEqual(result.returncode, 0, result.stderr)
        bundle = json.loads((out / 'bundle.json').read_text())
        self.assertEqual(bundle['model'], self.brief['model'])
        self.assertFalse(bundle['text']['enabled'])
        self.assertIn('NO visible text', (out / 'prompt.txt').read_text())
        self.assertEqual(self.run_cli('compile', output=out).returncode, 2)
        other = self.base / 'other'
        self.assertEqual(self.run_cli('compile', output=other).returncode, 0)
        self.assertEqual((out / 'bundle.json').read_bytes(), (other / 'bundle.json').read_bytes())

    def test_still_example_journey(self):
        self.brief = json.loads((ROOT / 'examples/still.json').read_text())
        for command in ('inspect', 'preflight'):
            result = self.run_cli(command)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data['mode'], 'IMAGE')
            self.assertFalse(data['ready_for_submission'])
            self.assertFalse(data['text']['enabled'])
            for name in ('temporal_continuity', 'motion_match', 'audio'):
                self.assertFalse(data['quality_review']['checks'][name]['applicable'])
        out = self.base / 'still'
        result = self.run_cli('compile', output=out)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(self.brief['idea'], (out / 'prompt.txt').read_text())
        self.assertIn('NO visible text', (out / 'prompt.txt').read_text())
        self.assertFalse(json.loads((out / 'bundle.json').read_text())['ready_for_submission'])

    def test_lore_baseline_survives_compile(self):
        self.brief['idea'] = 'User-authored fiction: the Warden rises after a battle.'
        out = self.base / 'lore'
        result = self.run_cli('compile', output=out)
        self.assertEqual(result.returncode, 0, result.stderr)
        prompt = (out / 'prompt.txt').read_text()
        data = json.loads((out / 'bundle.json').read_text())
        self.assertNotIn('Never talks prices', prompt)
        self.assertNotIn('model substitution', prompt)
        self.assertIn(self.brief['idea'], prompt)
        for phrase in ('ancient gatekeeper', 'Never talks prices', 'Unofficial community',
                       'not established lore', 'altered eyes, pupils'):
            self.assertIn(phrase, data['story_baseline'])
        self.assertFalse(json.loads((out / 'bundle.json').read_text())['ready_for_submission'])

    def test_provider_neutral_identity_handoff(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertNotIn('Higgsfield', json.dumps(data['adapter_plan']))
        for phrase in ('readable dark pupils', 'Never replace pupils with glowing eyes',
                       'shield on LEFT arm', 'spear in RIGHT hand'):
            self.assertIn(phrase, data['prompt'])
        self.assertFalse(data['quality_review']['no_drift_verified'])
        self.assertFalse(data['ready_for_submission'])

    def test_text_opt_in(self):
        self.brief['text'] = {'enabled': True, 'content': 'ELYSlUM'}
        out = self.base / 'text'
        self.assertEqual(self.run_cli('compile', output=out).returncode, 0)
        self.assertIn('ELYSlUM', (out / 'prompt.txt').read_text())
        self.brief['text']['enabled'] = False
        self.assertEqual(self.run_cli().returncode, 2)

    def test_invalid_fields_and_budget(self):
        for value in [0, -1, True, '1', float('inf'), float('nan'), None]:
            b = copy.deepcopy(self.brief)
            b['budget_usd'] = value
            self.assertEqual(self.run_cli(brief=b).returncode, 2, repr(value))
        for key in ['unknown', 'api_key']:
            b = dict(self.brief, **{key: 'not-a-secret'})
            self.assertEqual(self.run_cli(brief=b).returncode, 2)
        self.brief['references'][0]['unknown'] = 1
        self.assertEqual(self.run_cli().returncode, 2)

    def test_reference_validation(self):
        for location in ['../escape.png', '/absolute.png', 'file:///x', 'https://example.com/a?token=x', 'https://example.com/%2e%2e/x', 'a\\b.png', 'https://user:pass' + chr(64) + 'example.com/a', 'https://example.com/a#x']:
            b = copy.deepcopy(self.brief)
            b['references'][0]['source'] = location
            self.assertEqual(self.run_cli(brief=b).returncode, 2, location)
        self.brief['references'][0]['role'] = 'motion'
        self.assertEqual(self.run_cli().returncode, 2)

    def test_motion_requires_reviewed_clip_and_measurements(self):
        self.brief['motion']['match_source'] = True
        self.assertEqual(self.run_cli().returncode, 2)
        self.brief['references'].append({'id': 'walk', 'role': 'motion', 'source': 'references/walk.mp4', 'reviewed': True})
        self.brief['motion'].update({'reference_id': 'walk', 'cadence_steps_per_second': 1.2, 'camera': 'locked', 'timing': '0-1 settle, 1-3 step', 'weight': 'heavy planted foot', 'action': 'one step'})
        self.assertEqual(self.run_cli().returncode, 0)
        self.brief['motion']['motion_type'] = 'stepping'
        self.assertEqual(self.run_cli().returncode, 0)
        for motion_type in ('stepping', None):
            b = copy.deepcopy(self.brief)
            if motion_type is None:
                del b['motion']['motion_type']
            del b['motion']['cadence_steps_per_second']
            self.assertEqual(self.run_cli(brief=b).returncode, 2)
        self.brief['references'][-1]['reviewed'] = False
        self.assertEqual(self.run_cli().returncode, 2)

    def test_video_auto_intent(self):
        for idea in ('The Warden stands still and slowly turns his head in a video.',
                     'A head-turn video with a still camera.',
                     'The Warden stands still, then turns his head.'):
            self.brief['idea'] = idea
            out = self.base / ('video' + str(len(list(self.base.iterdir()))))
            result = self.run_cli('compile', output=out)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads((out / 'bundle.json').read_text())
            self.assertEqual(data['mode'], 'MINI')
            self.assertIn('Motion:', (out / 'prompt.txt').read_text())
            self.assertTrue(data['quality_review']['checks']['temporal_continuity']['applicable'])
            self.assertIn('First-frame approval required before animation.', data['blockers'])
        for idea in ('A portrait video', 'Create an image and a video',
                     'An image of the Warden for a bumper', 'A still of the Warden',
                     'Please draw an image of the Warden'):
            self.brief['idea'] = idea
            result = self.run_cli('compile', output=self.base / 'ambiguous')
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn('set mode explicitly', result.stderr)
            self.assertFalse((self.base / 'ambiguous').exists())
        self.brief['mode'] = 'MINI'
        self.assertEqual(self.run_cli().returncode, 0)

    def test_multiple_first_frames_rejected(self):
        for approved in (False, True):
            for reviewed in ((True, False), (False, True), (True, True), (False, False)):
                b = copy.deepcopy(self.brief)
                b['first_frame_approved'] = approved
                b['references'] += [dict(id='start' + str(i), role='first_frame',
                                         source='frames/start%d.png' % i, reviewed=value)
                                    for i, value in enumerate(reviewed)]
                result = self.run_cli('compile', brief=b, output=self.base / 'multiple')
                self.assertEqual(result.returncode, 2)
                self.assertIn('at most one first_frame', result.stderr)
                self.assertFalse((self.base / 'multiple').exists())

    def test_non_stepping_source_compile_and_validation(self):
        self.brief['idea'] = 'A video: the Warden stays still and turns his head.'
        self.brief['references'] += [
            dict(id='turn', role='motion', source='clips/turn.mp4', reviewed=True),
            dict(id='start', role='first_frame', source='frames/start.png',
                 reviewed=True, layout='single_frame')]
        self.brief['first_frame_approved'] = True
        motion = dict(match_source=True, motion_type='non_stepping', reference_id='turn',
                      camera='locked', timing='0-1s hold; 1-3s turn; 3-4s settle',
                      weight='feet planted, torso stable', action='restrained head turn')
        self.brief['motion'] = motion
        out = self.base / 'turn'
        result = self.run_cli('compile', output=out)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads((out / 'bundle.json').read_text())
        self.assertEqual(data['motion'], motion)
        self.assertEqual(data['mode'], 'MINI')
        self.assertIn(motion['timing'], (out / 'prompt.txt').read_text())
        self.assertFalse(data['ready_for_submission'])
        self.assertTrue(data['quality_review']['checks']['motion_match']['applicable'])
        for field, values in {
            'motion_type': [None, True, [], {}, 'head_turn', 'NON_STEPPING', 'stepping'],
            'cadence_steps_per_second': [0, 1.2, None, False],
            'timing': ['', None, [], 'slow turn then settle', '3-1s turn', '0-5s turn',
                       '0-0s hold', '-1-2s turn', '0-2s turn; 1-3s settle',
                       '0-1s hold; untimed turn', '0-1s', '0-1s hold;'],
            'reference_id': ['warden', 'missing'],
        }.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    b = copy.deepcopy(self.brief)
                    b['motion'][field] = value
                    result = self.run_cli('compile', brief=b, output=self.base / 'invalid')
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertNotIn('Traceback', result.stderr)
                    self.assertFalse((self.base / 'invalid').exists())
        for field in ('motion_type', 'reference_id', 'camera', 'timing', 'weight', 'action'):
            b = copy.deepcopy(self.brief)
            del b['motion'][field]
            self.assertEqual(self.run_cli(brief=b).returncode, 2, field)
        self.brief['references'][1]['reviewed'] = False
        self.assertEqual(self.run_cli().returncode, 2)
        self.brief['motion'] = dict(match_source=False, motion_type='non_stepping',
                                    cadence_steps_per_second=1)
        self.assertEqual(self.run_cli().returncode, 2)

    def test_bundled_default(self):
        del self.brief['references']
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        lock = data['identity_lock']
        self.assertEqual(lock['source'], 'assets/identity/elysian.webp')
        self.assertTrue(lock['source_bytes_verified'])
        self.assertEqual(lock['sha256'], hashlib.sha256((ROOT / lock['source']).read_bytes()).hexdigest())
        self.assertEqual(data['references'][0]['layout'], 'multi_panel')
        self.assertFalse(data['references'][0]['reviewed'])
        self.assertFalse(lock['approved'])
        self.assertEqual(json.loads(self.run_cli('preflight').stdout)['identity_lock'], lock)

    def test_bundled_corruption(self):
        checkout = self.base / 'engine'
        folder = checkout / 'assets/identity'
        folder.mkdir(parents=True)
        shutil.copyfile(ROOT / 'elysian_engine.py', checkout / 'elysian_engine.py')
        shutil.copyfile(ROOT / 'assets/identity/manifest.json', folder / 'manifest.json')
        sheet = folder / 'elysian.webp'
        data = (ROOT / 'assets/identity/elysian.webp').read_bytes()
        for replacement in (None, data[:-1], (ROOT / 'assets/warden-storm-preview.jpg').read_bytes()):
            if replacement is not None:
                sheet.write_bytes(replacement)
            for cmd in ('preflight', 'compile'):
                args = [sys.executable, '-B', str(checkout / 'elysian_engine.py'), cmd, str(ROOT / 'examples/still.json')]
                if cmd == 'compile':
                    args.extend(['--output', str(self.base / 'invalid')])
                result = subprocess.run(args, text=True, capture_output=True)
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertIn('identity', result.stderr)
                self.assertFalse((self.base / 'invalid').exists())

        scan = [sys.executable, '-B', str(ROOT / 'tools/release_scan.py'), '--root', str(checkout)]
        self.assertEqual(subprocess.run(scan, capture_output=True).returncode, 1)
        sheet.write_bytes(data)
        self.assertEqual(subprocess.run(scan, capture_output=True).returncode, 0)
        sheet.unlink()
        self.assertEqual(subprocess.run(scan, capture_output=True).returncode, 1)

    def test_bundled_lock_and_layout(self):
        self.brief['identity_lock'] = {'reference_id': 'warden', 'sha256': 'a' * 64}
        self.assertEqual(self.run_cli().returncode, 2)
        del self.brief['identity_lock']
        self.brief['references'][0]['layout'] = 'single_frame'
        self.assertEqual(self.run_cli().returncode, 2)

    def test_quality_defaults(self):
        data = json.loads(self.run_cli().stdout)
        self.assertEqual(data['quality_review']['status'], 'not_reviewed')
        self.assertFalse(data['identity_lock']['approved'])
        self.assertTrue(data['identity_lock']['source_bytes_verified'])
        self.assertFalse(data['quality_review']['no_drift_verified'])

    def test_identity_lock_validation(self):
        self.brief['references'][0]['source'] = 'private/alternate.png'
        lock = {'reference_id': self.brief['references'][0]['id'],
                'sha256': 'a' * 64, 'approved': True, 'evidence': 'Synthetic source reviewed.'}
        self.brief['identity_lock'] = lock
        self.brief['references'][0]['reviewed'] = True
        data = json.loads(self.run_cli().stdout)
        self.assertEqual(data['identity_lock']['status'], 'pass')
        self.assertFalse(data['identity_lock']['source_bytes_verified'])
        self.assertEqual(data['identity_lock']['source'], self.brief['references'][0]['source'])
        self.assertFalse(data['ready_for_submission'])
        for value in ['', 'a' * 63, 'g' * 64, 'a' * 64 + '\n', None, 123]:
            lock['sha256'] = value
            self.assertEqual(self.run_cli().returncode, 2)
        lock['sha256'] = 'A' * 64
        self.assertEqual(self.run_cli().returncode, 0)
        del lock['approved']
        self.assertFalse(json.loads(self.run_cli().stdout)['identity_lock']['approved'])
        lock['approved'] = True
        self.brief['references'][0]['reviewed'] = False
        self.assertEqual(self.run_cli().returncode, 2)
        self.brief['references'][0]['reviewed'] = True
        del lock['evidence']
        self.assertEqual(self.run_cli().returncode, 2)
        lock['evidence'] = 'Synthetic source reviewed.'
        lock['reference_id'] = 'missing'
        self.assertEqual(self.run_cli().returncode, 2)
        for value in (None, [], {}, {'reference_id': 'missing'}, {'verified': True}):
            self.brief['identity_lock'] = value
            result = self.run_cli()
            self.assertEqual(result.returncode, 2)
            self.assertNotIn('Traceback', result.stderr)

    def test_quality_failed_pending_and_pass(self):
        checks = {name: {'status': 'pass', 'evidence': 'Synthetic human review note.'}
                  for name in ('identity', 'anatomy_props', 'reference_finish', 'unwanted_text',
                               'temporal_continuity', 'motion_match', 'audio')}
        self.brief['quality_review'] = {'checks': checks}
        self.assertEqual(json.loads(self.run_cli().stdout)['quality_review']['status'], 'not_reviewed')
        self.brief['render'] = {'request_digest': 'a'*64, 'artifact_sha256': 'b'*64}
        review = json.loads(self.run_cli().stdout)['quality_review']
        self.brief['quality_review']['review_digest'] = review['review_digest']
        for key, value in [('idea', 'Snow'), ('model', 'other'),
                           ('render', dict(self.brief['render'], artifact_sha256='c'*64)),
                           ('render', dict(self.brief['render'], request_digest='d'*64))]:
            changed = dict(self.brief, **{key: value})
            stale = json.loads(self.run_cli(brief=changed).stdout)['quality_review']
            self.assertFalse(stale['bound'])
            self.assertEqual(stale['status'], 'not_reviewed')
            self.assertEqual(stale['checks']['identity']['status'], 'not_reviewed')
        for status in ('pass', 'fail', 'not_reviewed'):
            checks['identity']['status'] = status
            data = json.loads(self.run_cli().stdout)
            self.assertEqual(data['quality_review']['status'], status)
            self.assertFalse(data['quality_review']['no_drift_verified'])
            self.assertFalse(data['ready_for_submission'])
        del checks['identity']
        self.assertEqual(json.loads(self.run_cli().stdout)['quality_review']['status'], 'not_reviewed')

    def test_invalid_render_digests(self):
        for render in ({}, {'artifact_sha256': 'a'*64, 'request_digest': 'bad'}):
            self.assertEqual(self.run_cli(brief=dict(self.brief, render=render)).returncode, 2)

    def test_quality_malformed(self):
        for review in (None, [], {'review_digest': 'bad'}, {'unknown': True}, {'checks': []},
                       {'checks': {'identity': {'status': 'unknown'}}},
                       {'checks': {'identity': {'status': 'pass'}}},
                       {'checks': {'identity': {'status': 'pass', 'evidence': ' ', 'verified': True}}},
                       {'audio_required': False}):
            self.brief['quality_review'] = review
            result = self.run_cli()
            self.assertEqual(result.returncode, 2, result.stdout)
            self.assertNotIn('Traceback', result.stderr)

    def test_quality_text_exception_is_not_approval(self):
        self.brief['text'] = {'enabled': True, 'content': 'HELLO'}
        self.brief['quality_review'] = {'checks': {'unwanted_text': {'status': 'fail', 'evidence': 'Extra sheet labels.'}}}
        data = json.loads(self.run_cli().stdout)
        self.assertEqual(data['quality_review']['status'], 'fail')
        self.assertIn('HELLO', data['quality_review']['text_policy'])
        self.assertIn('No additional text', data['quality_review']['text_policy'])

    def test_sheet_and_first_frame_gates(self):
        self.brief['references'][0]['layout'] = 'multi_panel'
        self.brief['references'].append({'id': 'start', 'role': 'first_frame', 'source': 'frames/start.png', 'reviewed': True, 'layout': 'multi_panel'})
        self.assertEqual(self.run_cli().returncode, 2)
        self.brief['references'][-1]['layout'] = 'single_frame'
        self.brief['first_frame_approved'] = True
        self.assertEqual(self.run_cli().returncode, 0)
        self.brief['references'][-1]['source'] = self.brief['references'][0]['source']
        self.assertEqual(self.run_cli().returncode, 2)
        self.brief['references'][-1]['source'] = 'frames/start.png'
        del self.brief['references'][-1]['layout']
        data = json.loads(self.run_cli().stdout)
        self.assertIn('First-frame single-frame layout declaration pending.', data['blockers'])

    def test_quality_applicability(self):
        self.brief['mode'] = 'IMAGE'
        data = json.loads(self.run_cli().stdout)
        for name in ('temporal_continuity', 'motion_match', 'audio'):
            self.assertFalse(data['quality_review']['checks'][name]['applicable'])
        self.brief['mode'] = 'MINI'
        self.brief['quality_review'] = {'audio_required': False, 'audio_scope_notes': 'Silent output requested.'}
        data = json.loads(self.run_cli().stdout)
        self.assertFalse(data['quality_review']['checks']['audio']['applicable'])
        self.assertTrue(data['quality_review']['checks']['temporal_continuity']['applicable'])
        self.brief['quality_review']['checks'] = {'audio': {'status': 'fail', 'evidence': 'Unexpected audio despite silent scope.'}}
        self.assertEqual(json.loads(self.run_cli().stdout)['quality_review']['status'], 'fail')

    def test_output_safety(self):
        self.assertEqual(self.run_cli('compile', output=ROOT / 'generated').returncode, 2)
        self.assertEqual(self.run_cli('compile', output=self.base / '..' / 'escape').returncode, 2)
        self.assertEqual(self.run_cli('compile', output=self.base / 'missing' / 'bundle').returncode, 2)

    def test_forensics_and_clean_first_frame(self):
        self.brief['reference_forensics'] = {
            'observed_finish': 'Worn bronze with restrained specular highlights.',
            'production_family_hypothesis': 'CGI-like, not verified.',
            'exact_model_provenance': 'Unknown.'}
        self.brief['first_frame_approved'] = True
        self.assertEqual(self.run_cli().returncode, 2)
        self.brief['references'].append({'id': 'start', 'role': 'first_frame', 'source': 'frames/clean.png', 'reviewed': True})
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        package = json.loads(result.stdout)
        self.assertIn('never as animation start frames', package['prompt'])
        self.assertEqual(package['reference_forensics'], self.brief['reference_forensics'])
        self.brief['reference_forensics']['unknown'] = 'x'
        self.assertEqual(self.run_cli().returncode, 2)

    def test_wrong_types(self):
        for key, values in {
            'mode': [[], {}, None], 'idea': ['', None, 3],
            'model': [' x ', '', None], 'duration_seconds': [0, True, 121, float('nan')],
            'references': [None, [], [1]], 'motion': [[], {}, {'match_source': 'yes'}],
            'text': [[], {}, {'enabled': True}, {'enabled': 'yes'}],
            'first_frame_approved': [1, 'yes']
        }.items():
            for value in values:
                b = copy.deepcopy(self.brief)
                b[key] = value
                result = self.run_cli(brief=b)
                self.assertEqual(result.returncode, 2, (key, value, result.stderr))
                self.assertNotIn('Traceback', result.stderr)

    def test_scanner(self):
        root = self.base / 'release'
        root.mkdir()
        (root / 'README.md').write_text('Clean source documentation.\n')
        command = [sys.executable, str(ROOT / 'tools/release_scan.py'), '--root', str(root)]
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)
        (root / 'private.txt').write_text('/' + 'Users' + '/someone/private/file\n' + 'person' + chr(64) + 'example.com\n' + 'sk-' + 'a' * 30)
        (root / 'dist').mkdir()
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        findings = json.loads(result.stdout)['findings']
        self.assertEqual(len(findings), 4)
        self.assertNotIn('someone', result.stdout)

    def test_scanner_pinned_preview(self):
        root = self.base / 'media-release'
        (root / 'assets').mkdir(parents=True)
        preview = root / 'assets/warden-storm-preview.jpg'
        data = (ROOT / 'assets/warden-storm-preview.jpg').read_bytes()
        preview.write_bytes(data)
        command = [sys.executable, str(ROOT / 'tools/release_scan.py'), '--root', str(root)]
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)
        preview.write_bytes(data + b'changed')
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 1)
        preview.write_bytes(data)
        other = root / 'assets/other.jpg'
        other.write_bytes(data)
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 1)
        other.unlink()

    def test_scanner_rejects_symlink(self):
        root = self.base / 'media-release'
        (root / 'assets').mkdir(parents=True)
        preview = root / 'assets/warden-storm-preview.jpg'
        command = [sys.executable, str(ROOT / 'tools/release_scan.py'), '--root', str(root)]
        self.make_link(preview, ROOT / 'assets/warden-storm-preview.jpg')
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 1)

    def test_malformed_duplicate_and_unknown(self):
        source = self.base / 'bad.json'
        for text in ['{', '{"idea":"a","idea":"b"}', '[]']:
            source.write_text(text)
            p = subprocess.run([sys.executable, str(ROOT / 'elysian_engine.py'), 'inspect', str(source)], capture_output=True, text=True)
            self.assertEqual(p.returncode, 2)
            self.assertNotIn('Traceback', p.stderr)

    def test_mode_selection_and_exact_model(self):
        for idea, mode in [('a portrait', 'IMAGE'), ('one step', 'MINI'), ('a story in three shots', 'SCENE'), ('a bumper reveal', 'BUMPER')]:
            self.brief['idea'] = idea
            self.brief['model'] = 'Exact MODEL/v2.0'
            result = self.run_cli()
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data['mode'], mode)
            self.assertEqual(data['model'], 'Exact MODEL/v2.0')

    def test_invisible_model_characters_rejected(self):
        for model in ['a b', 'a b', 'a\x7fb', 'a b', 'a​b']:
            self.brief['model'] = model
            self.assertEqual(self.run_cli().returncode, 2, repr(model))

    def test_errors_locate_field_and_escape_untrusted_keys(self):
        self.brief['motion']['speed'] = 1
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertIn('motion: unknown fields: "speed"', result.stderr)
        del self.brief['motion']['speed']
        self.brief['references'][0]['extra'] = True
        self.assertIn('references[0]: unknown fields', self.run_cli().stderr)
        del self.brief['references'][0]['extra']
        self.brief['\x1b[31mred'] = 1
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertNotIn('\x1b', result.stderr)
        self.assertIn('\\u001b', result.stderr)

    def test_still_prompt_has_no_animation_directions(self):
        self.brief = json.loads((ROOT / 'examples/still.json').read_text())
        data = json.loads(self.run_cli().stdout)
        for phrase in ('Motion:', 'first frame', 'motion cadence', 'Reference forensics'):
            self.assertNotIn(phrase, data['prompt'])
        self.assertIn('one clean single-shot composition', data['prompt'])
        self.assertNotIn('motion plan', json.dumps(data['adapter_plan']))
        motion = json.loads(self.run_cli(brief=json.loads((ROOT / 'examples/brief.json').read_text())).stdout)
        self.assertIn('Motion:', motion['prompt'])
        self.assertIn('approved clean single-shot first frame', motion['prompt'])

    def make_link(self, link, target):
        try:
            link.symlink_to(target, target_is_directory=target.is_dir())
        except OSError as exc:
            if getattr(exc, 'winerror', None) == 1314:
                self.skipTest('Windows symlink privilege unavailable')
            raise

    def test_symlink_error_names_component(self):
        link = self.base / 'link'
        self.make_link(link, self.base)
        result = self.run_cli('compile', output=link / 'out')
        self.assertEqual(result.returncode, 2)
        self.assertIn(json.dumps(str(link)), result.stderr)
        self.assertFalse((self.base / 'out').exists())


if __name__ == '__main__':
    unittest.main()

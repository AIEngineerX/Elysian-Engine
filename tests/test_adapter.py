"""Adapter safety/contract tests with an explicitly synthetic external CLI.

These tests do not validate live paid-job response formats or generated media.
"""
import argparse
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import higgsfield_adapter as adapter

IDENTITY = '00000000-0000-4000-8000-000000000002'
FRAME = '00000000-0000-4000-8000-000000000003'
JOB = '00000000-0000-4000-8000-000000000004'


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.cli = self.base / 'provider-fixture.py'
        shutil.copyfile(ROOT / 'tests/fixtures/higgsfield_provider.py', self.cli)
        self.cli.chmod(0o700)
        self.config = self.base / 'fixture-config.json'
        self.log = self.base / 'fixture-log.jsonl'
        self.scenario = {}
        self.config.write_text('{}')
        self.env = dict(os.environ, ELYSIAN_FIXTURE_CONFIG=str(self.config), ELYSIAN_FIXTURE_LOG=str(self.log),
                        ELYSIAN_KLING_SCHEMA=str(ROOT / 'tests/fixtures/kling4_0_schema.json'))
        self.state = self.base / 'state'
        self.brief = {'idea': 'A composed guardian still', 'mode': 'IMAGE', 'model': 'nano_banana_flash',
                      'budget_usd': 1, 'references': [{'id': 'identity', 'role': 'identity',
                       'source': 'refs/identity.png', 'reviewed': True, 'layout': 'multi_panel'}],
                      'identity_lock': {'reference_id': 'identity', 'sha256': 'a' * 64,
                                        'approved': True, 'evidence': 'synthetic test approval'}}
        self.mapping = {'params': {'aspect_ratio': '16:9', 'resolution': '2k'}, 'references': {'identity': IDENTITY}}
        self.brief_path = self.base / 'brief.json'
        self.mapping_path = self.base / 'mapping.json'

    def scenario_set(self, **values):
        self.scenario.update(values)
        self.config.write_text(json.dumps(self.scenario))

    def call(self, command, *args, ok=True):
        result = subprocess.run([sys.executable, '-B', str(ROOT / 'higgsfield_adapter.py'),
                                 '--cli', str(self.cli), command, *map(str, args)],
                                env=self.env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0 if ok else 2, result.stderr + result.stdout)
        return json.loads(result.stdout) if ok else result.stderr

    def action(self, command, *args, **kwargs):
        return self.call(command, '--state', self.state, *args, **kwargs)

    def prepare(self, ok=True, edit_prompt=False):
        self.brief_path.write_text(json.dumps(self.brief))
        self.mapping_path.write_text(json.dumps(self.mapping))
        prompt = self.base / 'prompt.txt'
        prompt.write_text(adapter.engine.package(adapter.engine.load(self.brief_path))['prompt'], encoding='utf-8')
        if edit_prompt:
            prompt.write_text('different prompt')
        return self.call('prepare', '--brief', self.brief_path, '--prompt', prompt, '--config', self.mapping_path,
                         '--state', self.state, ok=ok)

    def approve(self):
        quote = self.action('quote')
        return self.action('approve', '--quote-digest', quote['quote_digest'], '--cap-credits', '3',
                           '--evidence', 'synthetic user consent')['approval_digest']

    def calls(self, pair):
        if not self.log.exists():
            return []
        return [x for x in map(json.loads, self.log.read_text().splitlines()) if x[:2] == pair]

    def video(self):
        self.brief.update(mode='MINI', model='seedance_2_0', duration_seconds=5, first_frame_approved=True)
        self.brief['references'].append({'id': 'frame', 'role': 'first_frame', 'source': 'refs/frame.png',
                                         'reviewed': True, 'layout': 'single_frame'})
        self.mapping['references']['frame'] = FRAME
        self.mapping['params'].update(resolution='720p', duration=5, mode='std', generate_audio=False)
        self.scenario_set(model='seedance_2_0')

    @unittest.skipUnless(os.environ.get('ELYSIAN_LIVE_CLI'), 'opt-in read-only installed CLI smoke')
    def test_live_read_only_doctor_and_prepare(self):
        self.cli = Path(os.environ['ELYSIAN_LIVE_CLI'])
        for model in ('nano_banana_flash', 'seedance_2_0', 'kling4_0'):
            result = self.call('doctor', '--model', model)
            self.assertTrue(result['ready'])
            self.assertFalse(result['paid_generation_tested'])
        self.prepare()
        self.state = self.base / 'video-state'
        self.video()
        self.prepare()
        self.state = self.base / 'kling-state'
        self.kling()
        self.prepare()
        request = adapter.load(self.state / 'request.json')
        self.assertNotIn('image_references', request['params'])
        self.assertEqual(request['params']['start_image'], FRAME)
        adapter.validate_payload(request)
        # Only schemas and readiness are read. Fictional UUIDs are not resolved,
        # quoted, uploaded or submitted during prepare.
        self.assertFalse((self.state / 'intent.json').exists())

    def kling(self):
        if len(self.brief['references']) == 1:
            self.video()
        self.brief.update(model='kling4_0', duration_seconds=10)
        self.mapping['params'] = {'mode': 'image-to-video', 'duration': 10,
                                  'resolution': '720p', 'aspect_ratio': '16:9', 'dynamic_range': 'sdr'}
        self.mapping['identity_conditioning'] = False
        self.scenario_set(model='kling4_0')

    def test_edited_prompt_refused_before_provider(self):
        self.assertIn('prompt differs', self.prepare(ok=False, edit_prompt=True))
        self.assertFalse(self.log.exists())
        self.assertFalse(self.state.exists())

    def test_bundled_identity_mapping(self):
        self.brief['references'][0]['source'] = adapter.engine.SHEET
        self.brief['identity_lock']['sha256'] = adapter.engine.verify_sheet()
        self.prepare()
        request = adapter.load(self.state / 'request.json')
        self.assertEqual(request['bundled_identity'], IDENTITY)
        self.assertIn(IDENTITY, request['params']['image_references'])
        request['bundled_identity'] = FRAME
        with self.assertRaisesRegex(ValueError, 'bundled identity'):
            adapter.validate_payload(request)
        request['bundled_identity'] = IDENTITY
        request['identity_lock']['sha256'] = '0' * 64
        (self.state / 'request.json').write_text(json.dumps(request))
        self.assertIn('bundled identity changed', self.action('quote', ok=False))
        self.assertFalse(self.calls(['generate', 'cost']))

    def test_still_ordered_references(self):
        self.brief['references'].insert(0, dict(role='scene', id='gate', reviewed=True, source='gate.png'))
        self.mapping['references']['gate'] = FRAME
        self.prepare()
        request = adapter.load(self.state / 'request.json')
        self.assertEqual(request['identity_references'], [IDENTITY])
        self.assertEqual(request['params']['image_references'], [FRAME, IDENTITY])
        self.assertIn('Image 1: scene', request['params']['prompt'])

    def test_case_variant_identity_cannot_be_first_frame(self):
        self.kling()
        identity = 'abcdefab-1234-4000-8000-000000000002'
        for frame in (identity, identity.upper()):
            with self.subTest(frame=frame):
                self.mapping['references'].update(identity=identity, frame=frame)
                self.assertIn('identity sheet cannot also be animation start', self.prepare(ok=False))
                self.assertFalse(self.state.exists())

    def test_state_validation_rejects_case_variant_identity_frame(self):
        self.kling()
        self.prepare()
        request = adapter.load(self.state / 'request.json')
        identity = 'abcdefab-1234-4000-8000-000000000002'
        request['identity_references'] = [identity]
        request['first_frame'] = identity.upper()
        request['params']['start_image'] = identity.upper()
        with self.assertRaisesRegex(ValueError, 'identity sheet cannot also be animation start'):
            adapter.validate_payload(request)

    def test_doctor_rejects_missing_adapter_capabilities(self):
        class SyntheticProvider:
            def context(self):
                return {'version': 'synthetic', 'workspace_id': IDENTITY}

            def run(self, *args, **kwargs):
                if args[:2] == ('account', 'status'):
                    return {'credits': 1}
                if args[:2] == ('model', 'get'):
                    return schema
                return 'synthetic help'

        for kind, params in (
                ('image', []),
                ('image', [{'name': 'prompt', 'type': 'string'}]),
                ('video', [{'name': 'prompt', 'type': 'string'}, {'name': 'image_references'}]),
                ('image', [{'name': 'prompt', 'type': 'integer'}, {'name': 'image_references'}])):
            with self.subTest(kind=kind, params=params):
                schema = {'job_type': 'synthetic_model', 'type': kind, 'params': params}
                with self.assertRaisesRegex(ValueError, 'model lacks adapter-required'):
                    adapter.execute(argparse.Namespace(command='doctor', model='synthetic_model'), SyntheticProvider())

    def test_doctor_supported_model_reports_readiness_scope(self):
        result = self.call('doctor', '--model', 'nano_banana_flash')
        self.assertTrue(result['ready'])
        self.assertEqual(result['readiness_scope'], 'cli_account_and_basic_model_capabilities')
        self.assertFalse(result['paid_generation_tested'])

    def test_kling_frame_only_pipeline_and_readback(self):
        self.kling()
        self.prepare()
        request = adapter.load(self.state / 'request.json')
        self.assertEqual(request['identity_references'], [IDENTITY])
        self.assertNotIn('image_references', request['params'])
        self.assertEqual(request['params']['start_image'], FRAME)
        approval = self.approve()
        self.action('approve-frame', '--reference-id', FRAME, '--evidence', 'synthetic frame approval')
        self.action('submit', '--approval-digest', approval)
        create = self.calls(['generate', 'create'])[0]
        self.assertIn('--start-image', create)
        self.assertNotIn('--image-references', create)
        self.assertNotIn('--generate_audio', create)
        with patch.dict(os.environ, self.env):
            job = adapter.get_job(adapter.Provider(str(self.cli)), JOB)
        self.assertEqual(adapter.output_urls(job), ['https://example.com/synthetic-output.mp4'])

    def test_kling_incompatible_modes_and_hdr_fail_before_quote(self):
        self.kling()
        for key, value in [('mode', 'text-to-video'), ('mode', 'video-edit'), ('dynamic_range', 'hdr')]:
            previous = self.mapping['params'][key]
            self.mapping['params'][key] = value
            self.prepare(ok=False)
            self.mapping['params'][key] = previous
        self.assertFalse(self.calls(['generate', 'cost']))
        self.assertFalse(self.state.exists())

    def test_identity_conditioning_is_explicit_boolean_and_still_required(self):
        for value in (False, 'false', None):
            self.mapping['identity_conditioning'] = value
            self.prepare(ok=False)

    def test_media_flags_match_installed_cli_help(self):
        # CLI 1.2.3 advertises these long flags; --image is a short alias.
        params = {'image_references': [IDENTITY, FRAME], 'video_references': [JOB],
                  'audio_references': [JOB], 'start_image': FRAME, 'end_image': FRAME}
        args = adapter.arguments('synthetic_model', params)
        self.assertEqual(args.count('--image-references'), 2)
        for flag in ('--video-references', '--audio-references', '--start-image', '--end-image'):
            self.assertIn(flag, args)
        for value in ('-h', '--help', '@secret.json'):
            with self.assertRaises(ValueError):
                adapter.arguments('synthetic_model', {'prompt': value})

    def test_result_url_parser_never_falls_back_to_input_or_thumbnail(self):
        for value in (None, '', 123):
            with self.assertRaises(ValueError):
                adapter.output_urls({'result_url': value, 'thumbnail_url': 'https://example.com/thumb'})
        with self.assertRaises(ValueError):
            adapter.output_urls({'params': {'url': 'https://example.com/input'}})

    def test_doctor_has_no_private_account_fields(self):
        result = self.call('doctor', '--model', 'nano_banana_flash')
        self.assertTrue(result['ready'])
        self.assertFalse(result['paid_generation_tested'])
        self.assertNotIn('credits', result)
        self.assertEqual(self.calls(['generate', 'create']), [['generate', 'create', '--help']])

    def test_still_prepare_quote_approve_submit_status_and_no_retry(self):
        result = self.prepare()
        self.assertFalse(result['frame_approval_required'])
        request = adapter.load(self.state / 'request.json')
        self.assertIn('NO visible text', request['params']['prompt'])
        self.assertEqual(request['params']['image_references'], [IDENTITY])
        approval = self.approve()
        result = self.action('submit', '--approval-digest', approval)
        self.assertTrue(result['submitted'])
        self.assertEqual(self.action('status')['status'], 'completed')
        self.action('submit', '--approval-digest', approval, ok=False)
        self.assertEqual(len(self.calls(['generate', 'create'])), 1)
        cost = self.calls(['generate', 'cost'])
        create = self.calls(['generate', 'create'])[0]
        self.assertEqual(cost[-1][2:], create[2:])
        self.assertEqual(create[create.index('--aspect_ratio') + 1], '16:9')
        self.assertEqual(create[create.index('--image-references') + 1], IDENTITY)
        intent = self.state / 'intent.json'
        self.assertEqual(adapter.load(intent)['approval_digest'], approval)
        self.assertEqual(adapter.load(intent)['request_digest'], adapter.digest(request))
        if os.name == 'posix':
            self.assertEqual(intent.stat().st_mode & 0o777, 0o600)

    def test_video_needs_separate_frame_consent(self):
        self.video()
        self.prepare()
        approval = self.approve()
        self.action('submit', '--approval-digest', approval, ok=False)
        self.assertFalse(self.calls(['generate', 'create']))
        self.action('approve-frame', '--reference-id', IDENTITY, '--evidence', 'wrong frame', ok=False)
        self.action('approve-frame', '--reference-id', FRAME, '--evidence', 'actual separate frame approval')
        self.action('submit', '--approval-digest', approval)
        create = self.calls(['generate', 'create'])[0]
        self.assertEqual(create[create.index('--start-image') + 1], FRAME)
        self.assertEqual(create[create.index('--generate_audio') + 1], 'false')
        self.assertEqual(create[create.index('--mode') + 1], 'std')

    def test_local_paths_urls_and_missing_reference_mapping_fail_before_quote(self):
        for value in ('local.png', '/absolute.png', 'https://example.com/image.png', '@file.json'):
            self.mapping['references']['identity'] = value
            self.prepare(ok=False)
        self.mapping['references'] = {}
        self.prepare(ok=False)
        self.assertFalse(self.calls(['generate', 'cost']))

    def test_explicit_modes_audio_and_duration_are_required(self):
        self.brief['mode'] = 'AUTO'
        self.prepare(ok=False)
        self.video()
        for key in ('mode', 'generate_audio', 'duration'):
            value = self.mapping['params'].pop(key)
            self.prepare(ok=False)
            self.mapping['params'][key] = value
        self.assertFalse(self.state.exists())

    def test_model_alias_and_invalid_params_refused(self):
        self.scenario_set(alias='different_model')
        self.prepare(ok=False)
        self.scenario_set(alias='nano_banana_flash')
        self.mapping['params']['resolution'] = 'invalid'
        self.prepare(ok=False)
        self.mapping['params']['resolution'] = '2k'
        self.mapping['params']['prompt'] = 'override'
        self.prepare(ok=False)

    def test_unapproved_identity_or_frame_refused(self):
        self.brief['identity_lock']['approved'] = False
        self.prepare(ok=False)
        self.brief['identity_lock']['approved'] = True
        self.video()
        self.mapping['references']['frame'] = IDENTITY
        self.prepare(ok=False)
        self.mapping['references']['frame'] = FRAME
        self.brief['first_frame_approved'] = False
        self.prepare(ok=False)

    def test_cap_and_digest_and_changed_quote_block_submission(self):
        self.prepare()
        quote = self.action('quote')
        self.action('approve', '--quote-digest', quote['quote_digest'], '--cap-credits', '2', '--evidence', 'x', ok=False)
        self.action('approve', '--quote-digest', 'wrong', '--cap-credits', '3', '--evidence', 'x', ok=False)
        self.action('approve', '--quote-digest', quote['quote_digest'], '--cap-credits', 'nan', '--evidence', 'x', ok=False)
        approval = self.action('approve', '--quote-digest', quote['quote_digest'], '--cap-credits', '3', '--evidence', 'x')['approval_digest']
        self.action('submit', '--approval-digest', 'wrong', ok=False)
        self.scenario_set(quote={'cost': 4})
        self.action('submit', '--approval-digest', approval, ok=False)
        self.assertFalse((self.state / 'intent.json').exists())
        self.assertFalse(self.calls(['generate', 'create']))

    def test_changed_request_and_workspace_block(self):
        self.prepare()
        approval = self.approve()
        self.scenario_set(workspace='00000000-0000-4000-8000-000000000009')
        self.action('submit', '--approval-digest', approval, ok=False)
        request = adapter.load(self.state / 'request.json')
        request['params']['prompt'] = 'changed'
        (self.state / 'request.json').write_text(json.dumps(request))
        self.action('submit', '--approval-digest', approval, ok=False)
        self.assertFalse(self.calls(['generate', 'create']))

    def test_tampered_media_state_cannot_upload_during_quote(self):
        self.prepare()
        request = adapter.load(self.state / 'request.json')
        request['params']['image_references'] = ['local.png']
        (self.state / 'request.json').write_text(json.dumps(request))
        self.action('quote', ok=False)
        self.assertFalse(self.calls(['generate', 'cost']))

    def test_uncertain_submission_blocks_retry_and_recovers_known_id(self):
        self.prepare()
        approval = self.approve()
        self.scenario_set(uncertain=True)
        self.action('submit', '--approval-digest', approval, ok=False)
        self.assertTrue((self.state / 'intent.json').exists())
        self.action('submit', '--approval-digest', approval, ok=False)
        self.action('status', ok=False)
        self.action('recover', '--job-id', JOB, '--evidence', 'synthetic operator reconciliation')
        self.assertEqual(self.action('status')['status'], 'completed')
        self.assertEqual(len(self.calls(['generate', 'create'])), 1)
        self.action('recover', '--job-id', FRAME, '--evidence', 'cannot replace known job', ok=False)

    def test_unknown_submission_shape_retains_intent(self):
        self.prepare()
        approval = self.approve()
        self.scenario_set(submission={'unexpected': []})
        self.action('submit', '--approval-digest', approval, ok=False)
        self.action('submit', '--approval-digest', approval, ok=False)
        self.assertEqual(len(self.calls(['generate', 'create'])), 1)
        self.assertTrue((self.state / 'submission.json').exists())

    def test_readback_identity_must_match(self):
        self.prepare()
        approval = self.approve()
        self.scenario_set(get_id=FRAME)
        self.action('submit', '--approval-digest', approval, ok=False)
        self.assertEqual(adapter.load(self.state / 'job.json')['id'], JOB)
        self.action('status', ok=False)

    def test_concurrent_submit_has_one_create(self):
        self.prepare()
        approval = self.approve()
        cmd = [sys.executable, '-B', str(ROOT / 'higgsfield_adapter.py'), '--cli', str(self.cli),
               'submit', '--state', str(self.state), '--approval-digest', approval]
        procs = [subprocess.Popen(cmd, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(2)]
        results = [p.communicate(timeout=30) for p in procs]
        self.assertEqual(sorted(p.returncode for p in procs), [0, 2], results)
        self.assertEqual(len(self.calls(['generate', 'create'])), 1)

    def test_fetch_real_provider_boundary_synthetic_network_bytes(self):
        self.prepare()
        approval = self.approve()
        self.action('submit', '--approval-digest', approval)
        args = argparse.Namespace(command='fetch', state=str(self.state), output=str(self.base / 'outputs'), max_bytes=100)
        # Network bytes intentionally synthetic, not an image decoding/visual test.
        with patch.dict(os.environ, self.env), patch.object(adapter.socket, 'getaddrinfo', return_value=[(2, 1, 6, '', ('93.184.216.34', 443))]), patch.object(adapter.urllib.request, 'build_opener') as opener:
            opener.return_value.open.return_value = io.BytesIO(b'synthetic fixture media')
            result = adapter.execute(args, adapter.Provider(str(self.cli)))
        self.assertEqual(result['retrieved'], 1)
        self.assertEqual(result['media_review'], 'not_reviewed')
        self.assertEqual((self.base / 'outputs/output-001.bin').read_bytes(), b'synthetic fixture media')
        self.assertEqual(adapter.load(self.base / 'outputs/manifest.json')['job_id'], JOB)

    def test_fetch_noncomplete_does_not_download(self):
        self.prepare()
        approval = self.approve()
        self.scenario_set(status='running')
        self.action('submit', '--approval-digest', approval)
        self.action('fetch', '--output', self.base / 'outputs', ok=False)
        self.assertFalse((self.base / 'outputs').exists())

    def test_download_private_network_and_redirects_refused(self):
        with patch.object(adapter.socket, 'getaddrinfo', return_value=[(2, 1, 6, '', ('127.0.0.1', 443))]):
            with self.assertRaises(ValueError):
                adapter.download('https://example.com/file', self.base / 'file', 10)
        with self.assertRaises(ValueError):
            adapter.NoRedirect().redirect_request(None, None, 302, '', {}, 'https://example.com/next')
        with self.assertRaises(ValueError):
            adapter.download('file:///etc/passwd', self.base / 'file', 10)

    def test_download_pins_public_ip_and_verifies_original_tls_host(self):
        # Exercise urllib/http.client against a synthetic socket, never the network.
        with patch.object(adapter.socket, 'getaddrinfo', return_value=[(2, 1, 6, '', ('93.184.216.34', 443))]) as dns, \
             patch.object(adapter.socket, 'create_connection') as connect, \
             patch.object(adapter.ssl, 'create_default_context') as tls, \
             patch.dict(os.environ, {'https_proxy': 'http://127.0.0.1:9999'}):
            sock = connect.return_value
            sock.makefile.return_value = io.BytesIO(b'HTTP/1.1 200 OK\r\nContent-Length: 4\r\n\r\ntest')
            tls.return_value.wrap_socket.return_value = sock
            result = adapter.download('https://example.com/output', self.base / 'pinned', 10)
            self.assertEqual(result['bytes'], 4)
            connect.assert_called_once_with(('93.184.216.34', 443), 60)
            tls.return_value.wrap_socket.assert_called_once_with(sock, server_hostname='example.com')
            dns.assert_called_once()

    def test_download_size_cap_and_empty_output(self):
        for content in (b'', b'0123456789ABCDEF'):
            with patch.object(adapter.socket, 'getaddrinfo', return_value=[(2, 1, 6, '', ('93.184.216.34', 443))]), patch.object(adapter.urllib.request, 'build_opener') as opener:
                opener.return_value.open.return_value = io.BytesIO(content)
                with self.assertRaises(ValueError):
                    adapter.download('https://example.com/file', self.base / 'file', 10)
            (self.base / 'file').unlink()

    def test_quote_shapes_fail_closed(self):
        for quote in ({}, {'cost': True}, {'cost': -1}, {'cost': 3, 'currency': 'USD'}, {'cost': 3, 'credits': 3}, {'cost': 3, 'adjustments': ['changed']}):
            with self.subTest(quote=quote), self.assertRaises(ValueError):
                adapter.quote_cost(quote)

    def test_state_symlink_refused(self):
        self.prepare()
        alias = self.base / 'alias'
        try:
            alias.symlink_to(self.state, target_is_directory=True)
        except OSError as exc:
            if getattr(exc, 'winerror', None) == 1314:
                self.skipTest('Windows symlink privilege unavailable')
            raise
        self.call('quote', '--state', alias, ok=False)
        self.assertFalse(self.calls(['generate', 'cost']))

    def test_source_prompt_is_data_not_shell(self):
        marker = self.base / 'must-not-exist'
        self.brief['idea'] = '--help; $(touch ' + str(marker) + ')'
        self.prepare()
        approval = self.approve()
        self.action('submit', '--approval-digest', approval)
        self.assertFalse(marker.exists())
        args = self.calls(['generate', 'create'])[0]
        self.assertEqual(args.count('--prompt'), 1)
        self.assertFalse('--help' in args)


if __name__ == '__main__':
    unittest.main()

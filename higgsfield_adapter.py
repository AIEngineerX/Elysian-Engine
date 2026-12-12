#!/usr/bin/env python3
"""Optional, single-job Higgsfield CLI adapter. No installation or implicit uploads.

State is private and must live outside this checkout. Approval records are operator
attestations, not authentication. Never delete an intent to retry a paid request.
"""
import argparse
import hashlib
import http.client
import ipaddress
import ssl
import json
import math
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import urllib.request
from urllib.parse import urlsplit
import uuid

import elysian_engine as engine

MEDIA = {'image_references', 'video_references', 'audio_references', 'start_image', 'end_image'}
RESERVED = {'wait', 'wait_timeout', 'wait_interval', 'json', 'help', 'no_color', 'count', 'batch', 'batch_size', 'num_images'}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def load(path):
    data = Path(path).read_bytes()
    engine.require(len(data) <= 2 * 1024 * 1024, 'JSON file too large')
    return json.loads(data, object_pairs_hook=engine.pairs,
                      parse_constant=lambda _: engine.require(False, 'nonfinite JSON'))


def save(path, value):
    # Exclusive creation and fsync are essential for the no-duplicate intent.
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(canonical(value) + b'\n')
        stream.flush()
        os.fsync(stream.fileno())
    if os.name == 'nt':
        # Windows CRT cannot open a directory for fsync. File data was flushed above.
        return
    directory = os.open(str(Path(path).parent), os.O_RDONLY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def hosted(value):
    engine.require(isinstance(value, str) and re.fullmatch(
        r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}', value),
        'media must be an existing hosted UUID; local paths and URLs are forbidden')
    return value


class Provider:
    def __init__(self, executable='higgsfield'):
        self.command = [executable]
        if Path(executable).suffix.lower() == '.py':
            self.command = [sys.executable, '-B', str(Path(executable).resolve())]

    def run(self, *args, raw=False):
        try:
            result = subprocess.run([*self.command, *args], stdin=subprocess.DEVNULL,
                                    capture_output=True, timeout=120, shell=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise ValueError('provider unavailable or timed out; no automatic retry') from exc
        # Provider output can include credentials, account details or private URLs.
        engine.require(result.returncode == 0, 'provider command failed; no automatic retry')
        if raw:
            return result.stdout.decode().strip()
        try:
            return json.loads(result.stdout, object_pairs_hook=engine.pairs)
        except (ValueError, UnicodeError) as exc:
            raise ValueError('unsupported provider JSON response; no automatic retry') from exc

    def context(self):
        version = self.run('version', raw=True)
        workspace = self.run('workspace', 'status', '--json')
        engine.require(isinstance(workspace, dict) and workspace.get('is_selected') is True,
                       'select a billing workspace separately before use')
        hosted(workspace.get('id'))
        return {'version': version, 'workspace_id': workspace['id']}


def schema_for(provider, model):
    engine.require(isinstance(model, str) and re.fullmatch(r'[a-zA-Z0-9_]+', model), 'invalid exact model ID')
    schema = provider.run('model', 'get', model, '--json')
    engine.require(schema.get('job_type') == model, 'model alias or substitution refused; use exact schema job_type')
    engine.require(schema.get('type') in ('image', 'video'), 'only image/video models supported')
    engine.require(isinstance(schema.get('params'), list), 'unsupported model schema')
    specs = {p['name']: p for p in schema['params']}
    required_media = 'start_image' if schema['type'] == 'video' else 'image_references'
    engine.require(specs.get('prompt', {}).get('type') == 'string' and required_media in specs,
                   'model lacks adapter-required prompt/reference capabilities')
    return schema


def arguments(model, params):
    result = [model]
    for name, value in sorted(params.items()):
        flag = '--' + (name.replace('_', '-') if name in MEDIA else name)
        values = value if name.endswith('_references') else [value]
        for item in values:
            rendered = item if isinstance(item, str) else json.dumps(item, allow_nan=False)
            engine.require(not rendered.startswith(('-', '@')), 'flag-like parameter values forbidden')
            result.extend([flag, rendered])
    return result


def prepare(args, provider):
    brief = engine.load(Path(args.brief))
    engine.require(brief.get('mode') in ('IMAGE', 'MINI', 'SCENE', 'BUMPER'), 'explicit brief mode required')
    engine.require(brief.get('identity_lock', {}).get('approved') is True, 'approved identity_lock required')
    engine.require(all(r['reviewed'] for r in brief['references']), 'all supplied references must be reviewed')
    prompt = Path(args.prompt).read_text(encoding='utf-8')
    engine.require(prompt == engine.package(brief)['prompt'], 'reviewed prompt differs from brief; recompile and review')
    config = load(args.config)
    engine.obj(config, ['params', 'references', 'identity_conditioning'], ['params', 'references'], 'adapter config')
    identity_conditioning = config.get('identity_conditioning', True)
    engine.require(type(identity_conditioning) is bool, 'identity_conditioning must be boolean')
    engine.require(isinstance(config['params'], dict) and isinstance(config['references'], dict), 'invalid config objects')
    refs = config['references']
    engine.require(set(refs) == {r['id'] for r in brief['references']}, 'map every brief reference ID exactly once')
    for value in refs.values():
        hosted(value)
    schema = schema_for(provider, brief['model'])
    is_video = brief['mode'] != 'IMAGE'
    engine.require(schema['type'] == ('video' if is_video else 'image'), 'model does not match explicit brief mode')
    params = dict(config['params'])
    engine.require(not (set(params) & (MEDIA | RESERVED | {'prompt'})), 'media/prompt/reserved overrides forbidden')
    specs = {p['name']: p for p in schema['params']}
    engine.require(set(params) <= set(specs), 'unknown model parameters')
    if 'mode' in specs:
        engine.require('mode' in params, 'model mode must be explicit, not a provider default')
    params['prompt'] = prompt
    identities = [refs[r['id']] for r in brief['references'] if r['role'] == 'identity']
    engine.require(is_video or identity_conditioning, 'stills require identity conditioning')
    if identity_conditioning:
        params['image_references'] = identities if is_video else [refs[r['id']] for r in brief['references']]
    frame = None
    if is_video:
        frames = [r for r in brief['references'] if r['role'] == 'first_frame']
        engine.require(brief.get('first_frame_approved') is True and len(frames) == 1
                       and frames[0].get('layout') == 'single_frame', 'approved single first frame required')
        frame = refs[frames[0]['id']]
        engine.require(all(uuid.UUID(frame) != uuid.UUID(identity) for identity in identities),
                       'identity sheet cannot also be animation start')
        params['start_image'] = frame
        if 'duration' in specs:
            engine.require(params.get('duration') == brief.get('duration_seconds', 4), 'explicit duration must match brief')
        if 'generate_audio' in specs:
            engine.require(type(params.get('generate_audio')) is bool, 'generate_audio must be explicit')
    motion = [refs[r['id']] for r in brief['references'] if r['role'] == 'motion']
    if motion:
        params['video_references'] = motion
    engine.require(set(params) <= set(specs), 'model cannot represent required reference roles')
    for name, spec in specs.items():
        engine.require(re.fullmatch(r'[a-z][a-z0-9_]*', name) and name not in RESERVED, 'unsupported schema parameter')
        if name not in params and spec.get('default') is not None:
            params[name] = spec['default']
    request = {'model': brief['model'], 'params': params, 'schema': schema,
               'context': provider.context(), 'first_frame': frame,
               'identity_lock': brief['identity_lock'], 'brief_digest': digest(brief),
               'identity_references': identities, 'identity_conditioning': identity_conditioning}
    if any(r['source'] == engine.SHEET for r in brief['references']):
        request['bundled_identity'] = refs[brief['identity_lock']['reference_id']]
    if not is_video:
        request['image_roles'] = [r['role'] for r in brief['references']]
    validate_payload(request)
    state = engine.output_dir(args.state)
    state.mkdir(mode=0o700)
    save(state / 'request.json', request)
    return {'prepared': True, 'request_digest': digest(request), 'frame_approval_required': bool(frame)}


def validate_payload(request):
    schema = request['schema']
    engine.require(request['model'] == schema['job_type'], 'request model/schema mismatch')
    specs = {p['name']: p for p in schema['params']}
    engine.require(set(request['params']) <= set(specs), 'unknown request parameters')
    for name, value in request['params'].items():
        engine.require(isinstance(name, str) and re.fullmatch(r'[a-z][a-z0-9_]*', name)
                       and name not in RESERVED, 'unsafe request parameter')
        if name in MEDIA:
            if name.endswith('_references'):
                engine.require(isinstance(value, list) and value, 'reference list required')
                for ref in value:
                    hosted(ref)
            else:
                hosted(value)
        else:
            kind = specs[name]['type']
            engine.require((kind == 'string' and isinstance(value, str) and not value.startswith('@'))
                           or (kind == 'integer' and type(value) is int)
                           or (kind == 'number' and type(value) in (int, float) and math.isfinite(value))
                           or (kind == 'boolean' and type(value) is bool), 'invalid request value')
            if 'enum' in specs[name]:
                engine.require(value in specs[name]['enum'], 'invalid request enum')
    engine.require('prompt' in request['params'], 'prompt required')
    identities = request.get('identity_references', [])
    engine.require(isinstance(identities, list) and identities, 'identity provenance required')
    for reference in identities:
        hosted(reference)
    if 'bundled_identity' in request:
        engine.require(request['bundled_identity'] in identities, 'bundled identity missing from identity mapping')
    conditioning = request.get('identity_conditioning')
    engine.require(type(conditioning) is bool, 'explicit identity conditioning required')
    if conditioning:
        images = request['params'].get('image_references', [])
        roles = request.get('image_roles', ['identity'] * len(images))
        allowed = ('identity', 'finish', 'scene') if schema['type'] == 'image' else ('identity',)
        engine.require(isinstance(roles, list) and len(roles) == len(images) and all(r in allowed for r in roles),
                       'invalid image reference roles')
        engine.require([ref for ref, role in zip(images, roles) if role == 'identity'] == identities,
                       'identity payload mismatch')
    else:
        engine.require(request['first_frame'] and 'image_references' not in request['params'],
                       'frame-only conditioning requires a first frame and no identity media')
    for name, spec in specs.items():
        engine.require(not spec.get('required') or name in request['params'], 'missing required request parameter')
    if request['model'] == 'kling4_0':
        params = request['params']
        images = len(params.get('image_references', [])) + bool(params.get('start_image')) + bool(params.get('end_image'))
        videos = len(params.get('video_references', []))
        engine.require(images <= 10 and images + videos <= 15, 'Kling reference limit exceeded')
        engine.require(not (params.get('dynamic_range') == 'hdr' and params.get('resolution') == '720p'),
                       'Kling HDR requires 1080p or 4k')
        engine.require(params.get('mode') in ('image-to-video', 'reference-to-video', 'video-edit'),
                       'Kling animation requires a reference-compatible mode')
        engine.require(params['mode'] != 'image-to-video' or (images > 0 and videos == 0),
                       'Kling image-to-video requires images only')
        engine.require(params['mode'] != 'video-edit' or videos > 0, 'Kling video-edit requires video')
    arguments(request['model'], request['params'])
    if request['first_frame']:
        frame = uuid.UUID(hosted(request['first_frame']))
        engine.require(all(frame != uuid.UUID(identity) for identity in identities),
                       'identity sheet cannot also be animation start')
        engine.require(request['params'].get('start_image') == request['first_frame'], 'first-frame payload mismatch')


def state_request(raw):
    path = Path(raw)
    engine.require(path.is_absolute() and '..' not in path.parts, 'state must be an absolute external path')
    engine.require(not any(p.is_symlink() for p in [path, *path.parents]), 'state symlinks forbidden')
    engine.require(engine.ROOT not in path.resolve().parents and path.resolve() != engine.ROOT, 'state must be outside checkout')
    for item in path.iterdir():
        engine.require(not item.is_symlink(), 'state file symlinks forbidden')
    request = load(path / 'request.json')
    validate_payload(request)
    return path, request


def quote_cost(quote):
    engine.require(isinstance(quote, dict), 'unsupported quote response')
    # Known credit-estimate field names; never infer a price from balances.
    values = [quote[k] for k in ('cost', 'credits', 'total_cost') if k in quote]
    engine.require(len(values) == 1 and type(values[0]) in (int, float)
                   and math.isfinite(values[0]) and values[0] >= 0, 'unsupported quote credit amount')
    engine.require(quote.get('currency', 'credits') == 'credits', 'quote currency must be credits')
    engine.require(not quote.get('adjustments'), 'provider adjustments require a new explicit payload')
    return values[0]


def same_context(provider, request):
    engine.require(provider.context() == request['context'], 'CLI version or workspace changed; prepare again')
    engine.require(schema_for(provider, request['model']) == request['schema'], 'model schema changed; prepare again')


def get_job(provider, job_id):
    hosted(job_id)
    result = provider.run('generate', 'get', job_id, '--json')
    if isinstance(result, dict) and 'jobs' in result:
        result = result['jobs']
    if isinstance(result, list) and len(result) == 1:
        result = result[0]
    engine.require(isinstance(result, dict) and result.get('id') == job_id, 'job readback identity mismatch/unsupported response')
    return result


def submission_id(result):
    if isinstance(result, dict):
        if 'job_ids' in result:
            result = result['job_ids']
        elif 'jobs' in result:
            result = result['jobs']
        elif 'id' in result:
            result = [result]
    engine.require(isinstance(result, list) and len(result) == 1, 'expected exactly one submitted job; recover manually')
    return hosted(result[0].get('id') if isinstance(result[0], dict) else result[0])


def snapshot(state, job):
    save(state / ('readback-' + uuid.uuid4().hex + '.json'), job)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('output redirects refused; inspect provider result manually')


def download(url, target, max_bytes):
    parts = urlsplit(url)
    engine.require(parts.scheme == 'https' and parts.hostname and not parts.username and not parts.password
                   and parts.port in (None, 443), 'output must be credential-free HTTPS')
    addresses = socket.getaddrinfo(parts.hostname, 443, type=socket.SOCK_STREAM)
    engine.require(addresses and all(ipaddress.ip_address(a[4][0]).is_global for a in addresses), 'nonpublic output host forbidden')
    # Pin the checked address while retaining hostname-based TLS verification.
    # Disable environment proxies: a proxy could resolve the hostname again.
    address = addresses[0][4][0]
    class PinnedHTTPS(http.client.HTTPSConnection):
        def connect(self):
            engine.require(not self._tunnel_host, 'proxy tunnels forbidden')
            sock = socket.create_connection((address, 443), self.timeout)
            try:
                self.sock = self._context.wrap_socket(sock, server_hostname=parts.hostname)
            except BaseException:
                sock.close()
                raise

    class PinnedHandler(urllib.request.HTTPSHandler):
        def https_open(self, req):
            return self.do_open(PinnedHTTPS, req, context=ssl.create_default_context())

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect(), PinnedHandler())
    with opener.open(url, timeout=60) as response, target.open('xb') as stream:
        total = 0
        checksum = hashlib.sha256()
        while True:
            chunk = response.read(min(1024 * 1024, max_bytes - total + 1))
            if not chunk:
                break
            total += len(chunk)
            engine.require(total <= max_bytes, 'download exceeds byte limit')
            stream.write(chunk)
            checksum.update(chunk)
        engine.require(total > 0, 'empty provider output')
    return {'file': target.name, 'bytes': total, 'sha256': checksum.hexdigest()}


def output_urls(job):
    # Deliberately do not recursively download arbitrary URLs in prompts/metadata.
    if 'result_url' in job:
        engine.require(isinstance(job['result_url'], str) and job['result_url'], 'missing completed result URL')
        return [job['result_url']]
    values = job.get('results', job.get('outputs', []))
    if isinstance(values, dict):
        values = [values]
    engine.require(isinstance(values, list) and values, 'no supported output list; inspect private readback')
    urls = []
    for item in values:
        if isinstance(item, dict) and 'raw' in item:
            item = item['raw']
        urls.append(item if isinstance(item, str) else item.get('url') if isinstance(item, dict) else None)
    engine.require(all(isinstance(url, str) for url in urls), 'unsupported output format')
    return list(dict.fromkeys(urls))


def execute(args, provider):
    if args.command == 'doctor':
        context = provider.context()
        account = provider.run('account', 'status', '--json')
        engine.require(isinstance(account, dict) and type(account.get('credits')) in (int, float), 'account not ready')
        for command in ('create', 'cost', 'get'):
            provider.run('generate', command, '--help', raw=True)
        schema = schema_for(provider, args.model) if args.model else None
        return {'ready': True, 'version': context['version'], 'workspace_selected': True,
                'readiness_scope': ('cli_account_and_basic_model_capabilities' if schema else 'cli_and_account'),
                'account_readable': True, 'model': schema['job_type'] if schema else None,
                'paid_generation_tested': False}
    if args.command == 'prepare':
        return prepare(args, provider)
    state, request = state_request(args.state)
    if 'bundled_identity' in request and args.command in ('quote', 'approve', 'submit'):
        engine.require(engine.verify_sheet() == request['identity_lock']['sha256'].lower(),
                       'bundled identity changed since preparation')
    request_hash = digest(request)
    intent_path = state / 'intent.json'
    if args.command in ('approve-frame', 'quote', 'approve'):
        engine.require(not intent_path.exists(), 'submission intent exists; recovery only, never retry')
    if args.command == 'approve-frame':
        engine.require(request['first_frame'] and args.reference_id == request['first_frame'], 'first frame reference mismatch')
        engine.text(args.evidence, 'frame approval evidence')
        save(state / 'frame-approval.json', {'request_digest': request_hash, 'reference_id': args.reference_id,
                                           'evidence': args.evidence})
        return {'frame_approved': True, 'spending_approved': False}
    if args.command == 'quote':
        same_context(provider, request)
        quote = provider.run('generate', 'cost', *arguments(request['model'], request['params']), '--json')
        cost = quote_cost(quote)
        record = {'request_digest': request_hash, 'quote': quote, 'credits': cost}
        save(state / 'quote.json', record)
        return {'quote_digest': digest(record), 'credits': cost, 'currency': 'credits', 'submitted': False}
    if args.command == 'approve':
        record = load(state / 'quote.json')
        engine.require(record['request_digest'] == request_hash and digest(record) == args.quote_digest, 'quote/request digest mismatch')
        engine.positive(args.cap_credits, 'credit cap')
        engine.require(quote_cost(record['quote']) <= args.cap_credits, 'quote exceeds credit cap')
        engine.text(args.evidence, 'spending approval evidence')
        approval = {'request_digest': request_hash, 'quote_digest': digest(record),
                    'cap_credits': args.cap_credits, 'evidence': args.evidence, 'max_submissions': 1}
        save(state / 'approval.json', approval)
        return {'approved': True, 'approval_digest': digest(approval), 'submitted': False}
    if args.command == 'submit':
        engine.require(not intent_path.exists(), 'submission intent exists; recovery only, never retry')
        quote = load(state / 'quote.json')
        approval = load(state / 'approval.json')
        engine.require(digest(approval) == args.approval_digest and approval['request_digest'] == request_hash
                       and approval['quote_digest'] == digest(quote) and quote['request_digest'] == request_hash,
                       'approval binding mismatch')
        engine.positive(approval['cap_credits'], 'credit cap')
        engine.require(approval['max_submissions'] == 1 and quote_cost(quote['quote']) <= approval['cap_credits'], 'invalid approved cap')
        if request['first_frame']:
            frame = load(state / 'frame-approval.json')
            engine.require(frame['request_digest'] == request_hash and frame['reference_id'] == request['first_frame'], 'separate frame approval required')
        same_context(provider, request)
        current = provider.run('generate', 'cost', *arguments(request['model'], request['params']), '--json')
        engine.require(quote_cost(current) <= approval['cap_credits'] and current == quote['quote'], 'live quote changed; prepare and approve again')
        save(intent_path, {'request_digest': request_hash, 'approval_digest': digest(approval),
                           'status': 'submission_may_have_occurred'})
        result = provider.run('generate', 'create', *arguments(request['model'], request['params']), '--json')
        save(state / 'submission.json', result)
        job_id = submission_id(result)
        save(state / 'job.json', {'id': job_id})
        job = get_job(provider, job_id)
        snapshot(state, job)
        return {'submitted': True, 'status': job.get('status'), 'job_record': 'job.json', 'creative_approval': False}
    engine.require(intent_path.exists(), 'no submission intent to recover')
    engine.require(load(intent_path)['request_digest'] == request_hash, 'request changed after submission intent')
    if args.command == 'recover':
        job_id = hosted(args.job_id)
        engine.text(args.evidence, 'recovery evidence')
        if (state / 'job.json').exists():
            engine.require(load(state / 'job.json')['id'] == job_id, 'cannot replace known job ID')
        job = get_job(provider, job_id)
        engine.require(job.get('job_type', job.get('job_set_type')) == request['model'], 'recovery model mismatch or missing job type')
        if not (state / 'job.json').exists():
            save(state / 'job.json', {'id': job_id, 'recovery_evidence': args.evidence})
    else:
        job = get_job(provider, load(state / 'job.json')['id'])
    snapshot(state, job)
    if args.command == 'fetch':
        engine.require(job.get('status') in ('completed', 'succeeded', 'success'), 'job not successfully complete')
        urls = output_urls(job)
        output = engine.output_dir(args.output)
        engine.require(args.max_bytes > 0, 'max bytes must be positive')
        output.mkdir(mode=0o700)
        files = [download(url, output / ('output-%03d.bin' % i), args.max_bytes) for i, url in enumerate(urls, 1)]
        save(output / 'manifest.json', {'job_id': job['id'], 'files': files, 'media_review': 'not_reviewed'})
        return {'retrieved': len(files), 'files': files, 'media_review': 'not_reviewed'}
    return {'status': job.get('status'), 'creative_approval': False, 'resubmitted': False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cli', default='higgsfield', help='trusted installed executable; never installed automatically')
    subs = parser.add_subparsers(dest='command', required=True)
    doctor = subs.add_parser('doctor')
    doctor.add_argument('--model')
    prep = subs.add_parser('prepare')
    prep.add_argument('--brief', required=True)
    prep.add_argument('--prompt', required=True, help='reviewed prompt.txt from this brief')
    prep.add_argument('--config', required=True)
    for name in ('approve-frame', 'quote', 'approve', 'submit', 'status', 'recover', 'fetch'):
        sub = subs.add_parser(name)
        sub.add_argument('--state', required=True)
        if name in ('approve-frame', 'approve', 'recover'):
            sub.add_argument('--evidence', required=True, help='record actual user approval/reconciliation, not inferred consent')
        if name == 'approve-frame':
            sub.add_argument('--reference-id', required=True)
        if name == 'approve':
            sub.add_argument('--quote-digest', required=True)
            sub.add_argument('--cap-credits', type=float, required=True)
        if name == 'submit':
            sub.add_argument('--approval-digest', required=True)
        if name == 'recover':
            sub.add_argument('--job-id', required=True)
        if name == 'fetch':
            sub.add_argument('--output', required=True)
            sub.add_argument('--max-bytes', type=int, default=512 * 1024 * 1024)
    prep.add_argument('--state', required=True)
    args = parser.parse_args(argv)
    try:
        print(json.dumps(execute(args, Provider(args.cli)), sort_keys=True))
        return 0
    except (ValueError, OSError, KeyError, TypeError, UnicodeError, RecursionError) as exc:
        # Do not print arbitrary provider responses or paths in terminal reports.
        print('error: ' + (str(exc) if isinstance(exc, ValueError) else type(exc).__name__) +
              '; inspect private state; never automatically retry submission', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())

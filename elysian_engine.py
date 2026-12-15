#!/usr/bin/env python3
"""Offline Elysian brief compiler. No network, provider execution or arbitrary asset reads."""
import argparse
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
SHEET = 'assets/identity/elysian.webp'
IDENTITY = ('Warden of Elysium: adult muscular figure, teal skin, red lips, pale '
            'half-lidded eyes with readable dark pupils, black-crested gunmetal helmet, dark armor and cape, '
            'bronze shield on LEFT arm, spear in RIGHT hand, sandals. '
            'Restrained deadpan; smirk is rare. Never replace pupils with glowing eyes or slits. Ancient, unhurried gatekeeper.')
LORE = ('Story baseline (community site https://elysian.earth/): ancient gatekeeper, '
        'field became city then chain; watches every block and admits what is fast enough. '
        'Deadpan, few words, no exclamation marks, unimpressed by speed or status. '
        'Never talks prices, makes promises, gets excited or speaks for others. '
        'Unofficial community character, not an official mascot or spokesperson. '
        'Creative interpretation: fast world, unhurried guardian. '
        'Label resurrection and invented battles as user-authored fiction, not established lore. '
        'Approved effects do not authorize altered eyes, pupils or facial identity. '
        'Site captions do not authorize subtitles or dialogue.')
NO_TEXT = ('NO visible text, logos, titles, captions, subtitles, watermarks or '
           'typographic overlays, generated OR added in postprocessing.')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def names(keys):
    # Keys come from untrusted JSON: ASCII-escape them so errors cannot inject terminal control sequences.
    return ', '.join(json.dumps(k) for k in sorted(keys))


def obj(value, allowed, required=(), where='brief'):
    require(isinstance(value, dict), where + ': expected JSON object')
    require(not (set(value) - set(allowed)), where + ': unknown fields: ' + names(set(value) - set(allowed)))
    require(set(required) <= set(value), where + ': missing required fields: ' + names(set(required) - set(value)))


def text(value, label):
    require(isinstance(value, str) and 0 < len(value) <= 8000 and bool(value.strip()), label + ' must be nonempty text (max 8000 characters)')
    require(not any(ord(c) < 32 and c not in '\n\t' for c in value), label + ' contains control characters')


def positive(value, label):
    require(type(value) in (int, float), label + ' must be a finite positive number')
    try:
        valid = math.isfinite(value) and value > 0
    except OverflowError:
        valid = False
    require(valid, label + ' must be a finite positive number')


def boolean(value, label):
    require(type(value) is bool, label + ' must be boolean')


def source(value):
    text(value, 'reference source')
    require(not any(c.isspace() for c in value), 'reference source cannot contain whitespace')
    decoded = unquote(value)
    require(not any(ord(c) < 32 or c.isspace() for c in decoded), 'encoded whitespace/control characters forbidden')
    require('%' not in decoded and '\\' not in decoded, 'ambiguous reference encoding')
    parts = urlsplit(decoded)
    require(not parts.query and not parts.fragment, 'reference query/fragment forbidden')
    if parts.scheme:
        require(parts.scheme == 'https' and bool(parts.hostname) and not parts.username and not parts.password, 'only credential-free HTTPS references allowed')
        require(parts.port in (None, 443), 'nonstandard reference port forbidden')
        path = parts.path
    else:
        require(not parts.netloc and not decoded.startswith('/') and ':' not in decoded, 'local reference must be relative')
        path = decoded
    require('..' not in path.split('/') and '.' not in path.split('/'), 'reference traversal forbidden')
    require(bool(PurePosixPath(path).suffix), 'reference must name a media file')
    return PurePosixPath(path).suffix.lower()


QUALITY_CHECKS = ('identity', 'anatomy_props', 'reference_finish', 'unwanted_text',
                  'temporal_continuity', 'motion_match', 'audio')


def validate_review(b):
    if 'identity_lock' in b:
        lock = b['identity_lock']
        obj(lock, ['reference_id', 'sha256', 'approved', 'evidence'], ['reference_id', 'sha256'], 'identity_lock')
        require(any(r['id'] == lock['reference_id'] and r['role'] == 'identity' for r in b['references']), 'identity_lock must identify an identity source authority')
        require(isinstance(lock['sha256'], str) and re.fullmatch(r'[a-fA-F0-9]{64}', lock['sha256']), 'identity_lock.sha256 must be exactly 64 hexadecimal characters')
        boolean(lock.get('approved', False), 'identity_lock.approved')
        if 'evidence' in lock or lock.get('approved', False):
            text(lock.get('evidence'), 'identity_lock.evidence')
        if lock.get('approved', False):
            require(any(r['id'] == lock['reference_id'] and r['reviewed'] for r in b['references']), 'identity lock approval requires reviewed source')
    if 'render' in b:
        keys = ['request_digest', 'artifact_sha256']
        obj(b['render'], keys, keys, 'render')
        for key in keys:
            require(isinstance(b['render'][key], str) and re.fullmatch('[0-9a-fA-F]{64}', b['render'][key]),
                    'render.' + key + ' must be a SHA256 digest')
    if 'quality_review' in b:
        review = b['quality_review']
        obj(review, ['checks', 'audio_required', 'audio_scope_notes', 'review_digest'], (), 'quality_review')
        if 'review_digest' in review:
            require(isinstance(review['review_digest'], str) and re.fullmatch('[0-9a-f]{64}', review['review_digest']),
                    'invalid quality_review.review_digest')
        if 'audio_required' in review:
            boolean(review['audio_required'], 'quality_review.audio_required')
        if 'audio_scope_notes' in review or review.get('audio_required') is False:
            text(review.get('audio_scope_notes'), 'quality_review.audio_scope_notes')
        checks = review.get('checks', {})
        obj(checks, QUALITY_CHECKS, (), 'quality_review.checks')
        for name, check in checks.items():
            obj(check, ['status', 'evidence'], ['status'], 'quality_review.checks.' + name)
            require(check['status'] in ('pass', 'fail', 'not_reviewed'), 'invalid quality status: ' + name)
            if 'evidence' in check or check['status'] != 'not_reviewed':
                text(check.get('evidence'), 'quality_review.' + name + '.evidence')


def review_report(b, mode, policy, prompt):
    review = b.get('quality_review', {})
    review_digest = None
    if 'render' in b:
        inputs = {k: v for k, v in b.items() if k != 'quality_review'}
        scope = [inputs, prompt, review.get('audio_required', mode != 'IMAGE'), review.get('audio_scope_notes', '')]
        review_digest = hashlib.sha256(json.dumps(scope, sort_keys=True).encode()).hexdigest()
    bound = review_digest is not None and review.get('review_digest') == review_digest
    checks = {}
    for name in QUALITY_CHECKS:
        applicable = True
        if name == 'temporal_continuity':
            applicable = mode != 'IMAGE'
        elif name == 'motion_match':
            applicable = mode != 'IMAGE' and b.get('motion', {}).get('match_source', False)
        elif name == 'audio':
            applicable = review.get('audio_required', mode != 'IMAGE')
        check = review.get('checks', {}).get(name, {})
        status = check.get('status', 'not_reviewed')
        if status == 'pass' and not bound:
            status = 'not_reviewed'
        checks[name] = {'status': status,
                        'evidence': check.get('evidence', ''), 'applicable': applicable,
                        'basis': 'human_declaration', 'machine_verified': False}
    # A declared failure remains visible even when its scope is not required.
    status = ('fail' if any(c['status'] == 'fail' for c in checks.values()) else
              'not_reviewed' if any(c['applicable'] and c['status'] != 'pass' for c in checks.values()) else 'pass')
    return {'status': status, 'checks': checks, 'review_digest': review_digest, 'bound': bound, 'no_drift_verified': False,
            'text_policy': policy, 'audio_scope_notes': review.get('audio_scope_notes', ''),
            'machine_checks': {'brief_schema': 'pass', 'media_inspection': 'not_reviewed'}}


def verify_sheet():
    path = ROOT / SHEET
    manifest = path.with_name('manifest.json')
    for item in (path.parent.parent, path.parent, path, manifest):
        require(not item.is_symlink(), 'bundled identity must not use symlinks')
    require(path.is_file() and manifest.is_file(), 'missing bundled identity sheet or manifest')
    info = json.loads(manifest.read_text(encoding='utf-8'), object_pairs_hook=pairs)
    require(isinstance(info, dict) and info.get('file') == SHEET and info.get('layout') == 'multi_panel'
            and info.get('authority') == 'canonical_identity', 'invalid bundled identity manifest')
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    require(digest == info.get('sha256'), 'bundled identity SHA256 mismatch')
    return digest


def validate(b):
    obj(b, ['idea', 'mode', 'model', 'budget_usd', 'duration_seconds', 'references', 'first_frame_approved', 'motion', 'text', 'reference_forensics', 'identity_lock', 'quality_review', 'scene_equipment', 'render'], ['idea', 'model', 'budget_usd'])
    if 'references' not in b:
        b = dict(b, references=[dict(id='warden', role='identity', source=SHEET, reviewed=False)])
    if 'scene_equipment' in b:
        equipment = b['scene_equipment']
        obj(equipment, ['right_hand', 'approved', 'evidence'], ['right_hand', 'approved', 'evidence'], 'scene_equipment')
        require(equipment['right_hand'] in ('spear', 'empty'), 'scene_equipment.right_hand must be spear or empty')
        boolean(equipment['approved'], 'scene_equipment.approved')
        require(equipment['approved'], 'scene_equipment requires explicit approval')
        text(equipment['evidence'], 'scene_equipment.evidence')
    if 'reference_forensics' in b:
        forensic = b['reference_forensics']
        obj(forensic, ['observed_finish', 'production_family_hypothesis', 'exact_model_provenance'], ['observed_finish'], 'reference_forensics')
        for key, value in forensic.items():
            text(value, 'reference_forensics.' + key)
    text(b['idea'], 'idea')
    text(b['model'], 'model')
    require(b['model'] == b['model'].strip() and b['model'].isprintable(), 'model must be exact, without surrounding whitespace, line breaks or invisible characters')
    positive(b['budget_usd'], 'budget_usd')
    positive(b.get('duration_seconds', 4), 'duration_seconds')
    require(b.get('duration_seconds', 4) <= 120, 'duration_seconds maximum is 120')
    require(b.get('mode', 'AUTO') in ('AUTO', 'IMAGE', 'MINI', 'SCENE', 'BUMPER'), 'invalid mode')
    refs = b['references']
    require(isinstance(refs, list) and 1 <= len(refs) <= 32, 'references must contain 1..32 entries')
    ids = set()
    for index, r in enumerate(refs):
        obj(r, ['id', 'role', 'source', 'reviewed', 'layout'], ['id', 'role', 'source', 'reviewed'], 'references[%d]' % index)
        require(isinstance(r['id'], str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,63}', r['id']), 'invalid reference id')
        require(r['id'] not in ids, 'duplicate reference id')
        ids.add(r['id'])
        require(r['role'] in ('identity', 'motion', 'first_frame', 'finish', 'scene'), 'invalid reference role')
        boolean(r['reviewed'], 'reviewed')
        if 'layout' in r:
            require(r['role'] != 'motion' and r['layout'] in ('single_frame', 'multi_panel'), 'layout requires a still and single_frame or multi_panel')
            require(r['role'] != 'first_frame' or r['layout'] == 'single_frame', 'multi-panel sheets cannot be first frames')
        ext = source(r['source'])
        require(ext in (('.mp4', '.mov', '.webm') if r['role'] == 'motion' else ('.png', '.jpg', '.jpeg', '.webp')), 'reference extension does not match role')
    require(any(r['role'] == 'identity' for r in refs), 'identity still reference required')
    bundled = [r for r in refs if r['source'] == SHEET]
    if bundled:
        ref = bundled[0]
        require(len(bundled) == 1 and ref['role'] == 'identity' and ref.get('layout', 'multi_panel') == 'multi_panel',
                'bundled identity must appear once as a multi-panel identity')
        digest = verify_sheet()
        b = dict(b, references=[dict(r, layout='multi_panel') if r is ref else r for r in refs])
        refs = b['references']
        b.setdefault('identity_lock', {'reference_id': ref['id'], 'sha256': digest})
    sheet_sources = {r['source'] for r in refs if r.get('layout') == 'multi_panel'}
    require(not any(r['role'] == 'first_frame' and r['source'] in sheet_sources for r in refs), 'declared multi-panel source cannot also be a first frame')
    approved = b.get('first_frame_approved', False)
    boolean(approved, 'first_frame_approved')
    require(sum(r['role'] == 'first_frame' for r in refs) <= 1, 'references allow at most one first_frame, regardless of review or approval')
    if approved:
        require(sum(r['role'] == 'first_frame' and r['reviewed'] for r in refs) == 1, 'approval requires exactly one reviewed first_frame')
    t = b.get('text', {'enabled': False})
    obj(t, ['enabled', 'content'], ['enabled'], 'text')
    boolean(t['enabled'], 'text.enabled')
    if t['enabled']:
        text(t.get('content'), 'text.content')
    else:
        require('content' not in t, 'text content requires explicit enabled=true')
    m = b.get('motion', {'match_source': False})
    obj(m, ['match_source', 'motion_type', 'reference_id', 'cadence_steps_per_second', 'camera', 'timing', 'weight', 'action'], ['match_source'], 'motion')
    boolean(m['match_source'], 'motion.match_source')
    motion_type = m.get('motion_type', 'stepping')
    require(isinstance(motion_type, str) and motion_type in ('stepping', 'non_stepping'), 'motion.motion_type must be stepping or non_stepping')
    require(motion_type != 'non_stepping' or 'cadence_steps_per_second' not in m, 'non_stepping motion forbids cadence_steps_per_second')
    for field in ('camera', 'timing', 'weight', 'action'):
        if field in m:
            text(m[field], 'motion.' + field)
    if 'cadence_steps_per_second' in m:
        positive(m['cadence_steps_per_second'], 'cadence_steps_per_second')
    if 'reference_id' in m:
        require(any(r['id'] == m['reference_id'] and r['role'] == 'motion' for r in refs), 'motion.reference_id must identify a motion clip')
    if m['match_source']:
        require(all(k in m for k in ('reference_id', 'camera', 'timing', 'weight', 'action')), 'source matching requires camera, timing, weight, action and reference_id')
        if motion_type == 'stepping':
            require('cadence_steps_per_second' in m, 'stepping source matching requires measured cadence_steps_per_second')
        else:
            validate_timing(m['timing'], b.get('duration_seconds', 4))
        require(any(r['id'] == m['reference_id'] and r['role'] == 'motion' and r['reviewed'] for r in refs), 'source matching requires reviewed motion clip')
    validate_review(b)
    if bundled:
        lock = b['identity_lock']
        require(lock['reference_id'] == ref['id'] and lock['sha256'].lower() == digest,
                'identity_lock must match the bundled identity and SHA256')
    return b


def validate_timing(value, duration):
    # Non-stepping source timing: semicolon-separated seconds ranges + descriptions.
    previous_end = 0.0
    for beat in value.split(';'):
        match = re.fullmatch(r'\s*([0-9]+(?:\.[0-9]+)?)-([0-9]+(?:\.[0-9]+)?)s\s+(\S.*)', beat.strip())
        if match is None:
            raise ValueError('non_stepping source timing requires start-ends description beats separated by semicolons')
        start, end = float(match[1]), float(match[2])
        require(previous_end <= start < end <= duration, 'non_stepping timing ranges must be ordered, nonoverlapping and within duration_seconds')
        previous_end = end


def pairs(items):
    result = {}
    for k, v in items:
        require(k not in result, 'duplicate JSON key: ' + json.dumps(k))
        result[k] = v
    return result


def load(path):
    with path.open('rb') as f:
        data = f.read(262145)
    require(len(data) <= 262144, 'brief exceeds 256 KiB')
    return validate(json.loads(data.decode('utf-8'), object_pairs_hook=pairs))


def mode_for(b):
    if b.get('mode', 'AUTO') != 'AUTO':
        return b['mode']
    idea = b['idea'].lower().strip()
    # Only leading output requests select special modes, never 'stands still'.
    prefix = r'^(?:(?:create|make|generate)\s+)?(?:(?:a|an|the)\s+)?'
    patterns = (('BUMPER', r'(?:bumper|intro|outro)\b'),
                ('SCENE', r'(?:scene|storyboard|story in \w+ shots)\b'),
                ('IMAGE', r'(?:image|still image|still photo|portrait|poster)\b'))
    selected = next((mode for mode, pattern in patterns if re.search(prefix + pattern, idea)), None)
    # Mixed output vocabulary is deliberately rejected, not resolved by priority.
    image = bool(re.search(r'\b(?:image|portrait|poster|still photo)\b', idea))
    video = bool(re.search(r'\b(?:video|animation|animate|clip|bumper|intro|outro|storyboard|shots)\b', idea))
    require(not (image and video), 'ambiguous AUTO output intent; set mode explicitly')
    require(selected is not None or not (image or re.search(prefix + r'still\b', idea)), 'unclear AUTO image intent; set mode explicitly')
    return selected or 'MINI'


def package(b):
    mode = mode_for(b)
    duration = b.get('duration_seconds', 4)
    m = b.get('motion', {'match_source': False})
    t = b.get('text', {'enabled': False})
    policy = ('Only this explicitly requested visible text is allowed: ' + json.dumps(t['content']) + '. No additional text or logos, including in postprocessing.') if t['enabled'] else NO_TEXT
    art_refs = any(r['role'] in ('finish', 'scene') for r in b['references'])
    require(not art_refs or mode == 'IMAGE', 'finish and scene references require IMAGE mode')
    shots = [{'index': 1, 'beat': 'single composed still'}]
    if mode != 'IMAGE':
        beats = {'SCENE': ['establish', 'action', 'settle'], 'MINI': ['single continuous action'],
                 'BUMPER': ['brief reveal, end on a clear hold']}[mode]
        shots = [{'index': i + 1, 'beat': beat, 'start_seconds': round(duration * i / len(beats), 3),
                  'end_seconds': round(duration * (i + 1) / len(beats), 3)} for i, beat in enumerate(beats)]
        require(all(s['end_seconds'] > s['start_seconds'] for s in shots),
                'duration_seconds too short: every shot must span at least one millisecond after rounding')
    identity = IDENTITY
    if b.get('scene_equipment', {}).get('right_hand') == 'empty':
        identity = identity.replace('spear in RIGHT hand', 'RIGHT hand empty; no spear in this scene')
    sections = [identity, b['idea']]
    if not any(r['role'] == 'finish' for r in b['references']):
        sections.append('Preserve the reference style unless the scene specifies a different finish.')
    if mode == 'IMAGE':
        require(all(r['role'] in ('identity', 'finish', 'scene') for r in b['references']),
                'IMAGE requires still references only')
        if art_refs:
            roles = {'identity': 'identity only, face, proportions and costume',
                     'finish': 'finish only, materials and rendering style',
                     'scene': 'scene only, composition, lighting and environment'}
            sections.append('\n'.join(f"Image {i}: {roles[r['role']]}" for i, r in enumerate(b['references'], 1)))
        sections.append('Produce one clean single-shot composition. Exclude sheet labels, panel dividers and duplicate figures.')
    else:
        timing = '; '.join(f"{s['start_seconds']:g}-{s['end_seconds']:g}s {s['beat']}" for s in shots)
        if 'timing' in m:
            timing = ', '.join(s['beat'] for s in shots) + '. Follow the specified timing'
        sections.append('Motion: ' + timing + '.')
        for field in ('action', 'camera', 'weight', 'timing', 'cadence_steps_per_second'):
            if field in m:
                sections.append(field.replace('_', ' ').capitalize() + ': ' + str(m[field]))
        sections.append('Use the approved clean single-shot first frame. Use identity sheets only for identity, never as animation start frames.')
    sections += ['Preserve handedness, anatomy and grounded weight.', policy]
    prompt = '\n\n'.join(sections) + '\n'
    blockers = ['Installed provider/model schema and capabilities not checked.', 'Quote not obtained; budget is a ceiling, not a quote.', 'Asset availability, rights and review declarations require human verification.', 'Explicit live submission authorization required.']
    declared_lock = b.get('identity_lock', {})
    authority = next((r for r in b['references'] if r['id'] == declared_lock.get('reference_id')), {})
    lock = dict(declared_lock, approved=declared_lock.get('approved', False),
                source=authority.get('source'), authority='source_identity',
                status='pass' if declared_lock.get('approved', False) else 'not_reviewed',
                basis='human_declaration', source_bytes_verified=authority.get('source') == SHEET)
    review = review_report(b, mode, policy, prompt)
    if lock['status'] != 'pass':
        blockers.append('SHA256-pinned source identity approval pending.')
    if review['status'] != 'pass':
        blockers.append('Quality review ' + review['status'] + '; no no-drift claim permitted.')
    if mode != 'IMAGE' and not any(r['role'] == 'first_frame' and r['reviewed'] and r.get('layout') == 'single_frame' for r in b['references']):
        blockers.append('First-frame single-frame layout declaration pending.')
    if not all(r['reviewed'] for r in b['references'] if r['role'] == 'identity'):
        blockers.append('Identity still review pending.')
    if mode != 'IMAGE' and not b.get('first_frame_approved', False):
        blockers.append('First-frame approval required before animation.')
    if any(not r['reviewed'] and r['role'] in ('finish', 'scene') for r in b['references']):
        blockers.append('Art reference review pending.')
    if not m['match_source'] and mode != 'IMAGE':
        blockers.append('No source-motion match established; motion is creative direction only.')
    bundle = {
        'format_version': 2, 'story_baseline': LORE, 'mode': mode, 'model': b['model'],
        'budget_usd': b['budget_usd'], 'references': b['references'], 'text': t,
        'shots': shots, 'prompt': prompt, 'identity_lock': lock, 'quality_review': review,
        'ready_for_submission': False, 'blockers': blockers,
        'reference_forensics': b.get('reference_forensics', {}),
        'adapter_plan': {
            'execution': 'manual only; no executable argv emitted without installed CLI schema verification',
            'model_exact': b['model'], 'fallback_allowed': False,
            'steps': [
                'Inspect the selected provider interface documentation and exact model input schema.',
                'Map this bundle to documented reference roles and model parameters; stop on unsupported requirements.',
                'Obtain current quote using installed documented interface; compare total USD including all shots to budget_usd.',
                'Obtain approval of identity and exact quoted request.' if mode == 'IMAGE' else
                'Obtain approval of identity, first frame, motion plan and exact quoted request.',
                'Submit only after explicit authorization; preserve exact model and read back result.'
            ]
        }
    }
    for key in ('render', 'scene_equipment'):
        if key in b:
            bundle[key] = dict(b[key])
    if mode != 'IMAGE':
        bundle.update(first_frame_approved=b.get('first_frame_approved', False), motion=m)
    return bundle


def output_dir(raw):
    p = Path(raw).expanduser()
    require(p.is_absolute(), 'output must be an explicit absolute path')
    require('..' not in p.parts, 'output traversal forbidden')
    link = next((x for x in [p] + list(p.parents) if x.is_symlink()), None)
    require(link is None, 'output symlinks forbidden: %s is a symlink; pass a fully resolved path' % json.dumps(str(link)))
    resolved = p.resolve()
    require(resolved != ROOT and ROOT not in resolved.parents, 'output must be outside repository')
    require(p.parent.is_dir(), 'output parent must already exist')
    require(not p.exists(), 'output already exists; choose a fresh directory')
    return p


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['inspect', 'preflight', 'compile'])
    parser.add_argument('brief', type=Path)
    parser.add_argument('--output', help='new absolute directory outside repository; parent must exist')
    args = parser.parse_args()
    try:
        require(args.command == 'compile' or args.output is None, '--output is only valid with compile')
        brief = load(args.brief)
        b = package(brief)
        if args.command == 'preflight':
            setup = {}
            if brief.get('mode', 'AUTO') == 'AUTO':
                setup['mode'] = 'Select an explicit mode before provider preparation.'
            if brief['model'] == 'REPLACE_WITH_EXACT_INSTALLED_MODEL_ID':
                setup['model'] = 'Replace the example model ID.'
            pending = [r['id'] for r in brief['references'] if not r['reviewed']]
            if pending:
                setup['unreviewed_references'] = pending
            b = {key: b[key] for key in ('mode', 'model', 'text', 'identity_lock', 'quality_review', 'ready_for_submission', 'blockers')}
            b['setup_required'] = setup
        if args.command == 'compile':
            require(args.output is not None, 'compile requires --output')
            p = output_dir(args.output)
            p.mkdir(mode=0o700)
            files = {'bundle.json': json.dumps(b, indent=2, sort_keys=True) + '\n', 'prompt.txt': b['prompt'], 'handoff.json': json.dumps(b['adapter_plan'], indent=2, sort_keys=True) + '\n'}
            for name, content in files.items():
                with (p / name).open('x', encoding='utf-8') as f:
                    f.write(content)
            print(json.dumps({'compiled': True, 'rendered': False, 'files': sorted(files)}))
        else:
            print(json.dumps(b, indent=2, sort_keys=True))
        return 0
    except (ValueError, OSError, UnicodeError, RecursionError) as exc:
        print('error: ' + str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())

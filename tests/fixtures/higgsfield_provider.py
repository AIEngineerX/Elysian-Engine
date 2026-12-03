#!/usr/bin/env python3
"""EXTERNAL PROVIDER TEST DOUBLE, not captured/live provider results.

Exercises the actual adapter subprocess boundary without credentials/network/spend.
Model parameter names/types mirror read-only CLI 1.2.3 schema inspection. Quote,
submission and job responses are synthetic contract cases, NOT paid-run evidence.
Job readback keys mirror an authorized completed-job inspection; values are synthetic.
All UUIDs are deliberately fictional. Config/log files are test-owned temp files.
"""
import json
import os
import sys
from pathlib import Path

args = sys.argv[1:]
config = json.loads(Path(os.environ['ELYSIAN_FIXTURE_CONFIG']).read_text())
with Path(os.environ['ELYSIAN_FIXTURE_LOG']).open('a') as stream:
    stream.write(json.dumps(args) + '\n')
if config.get('fail') == args[:2]:
    print('fixture intentional failure', file=sys.stderr)
    sys.exit(7)
if '--help' in args or args == ['version']:
    print('external fixture CLI 1.2.3' if args == ['version'] else 'external fixture help')
    sys.exit()
if args[:2] == ['workspace', 'status']:
    result = {'is_selected': True, 'id': config.get('workspace', '00000000-0000-4000-8000-000000000001')}
elif args[:2] == ['account', 'status']:
    result = {'credits': 100}
elif args[:2] == ['model', 'get']:
    video = args[2] in ('seedance_2_0', 'kling4_0')
    params = [
        {'name': 'prompt', 'type': 'string', 'required': True, 'default': None},
        {'name': 'image_references', 'type': 'array', 'required': False, 'default': None},
        {'name': 'aspect_ratio', 'type': 'string', 'default': '1:1', 'enum': ['1:1', '16:9']},
        {'name': 'resolution', 'type': 'string', 'default': '720p' if video else '1k',
         'enum': ['720p', '1080p'] if video else ['1k', '2k', '4k']},
    ]
    if video:
        params += [
            {'name': 'mode', 'type': 'string', 'default': 'std', 'enum': ['std', 'fast']},
            {'name': 'duration', 'type': 'integer', 'default': 5},
            {'name': 'start_image', 'type': 'object|null', 'default': None},
            {'name': 'video_references', 'type': 'array', 'default': None},
            {'name': 'generate_audio', 'type': 'boolean', 'default': True},
        ]
    result = {'job_type': config.get('alias', args[2]), 'type': 'video' if video else 'image',
              'params': params, 'rules': []}
    if args[2] == 'kling4_0':
        result = json.loads(Path(os.environ['ELYSIAN_KLING_SCHEMA']).read_text())
elif args[:2] == ['generate', 'cost']:
    result = config.get('quote', {'cost': 3})
elif args[:2] == ['generate', 'create']:
    result = config.get('submission', {'id': '00000000-0000-4000-8000-000000000004'})
    if config.get('uncertain'):
        print('intentional synthetic lost response', file=sys.stderr)
        sys.exit(9)
elif args[:2] == ['generate', 'get']:
    result = {'id': config.get('get_id', args[2]), 'status': config.get('status', 'completed'),
              'job_type': config.get('model', 'nano_banana_flash'),
              'params': {'mode': 'image-to-video', 'medias': [{'role': 'start_image',
                         'data': {'id': '00000000-0000-4000-8000-000000000003', 'type': 'image_job',
                                  'url': 'https://example.com/synthetic-input.png'}}]},
              'result_url': 'https://example.com/synthetic-output.mp4',
              'thumbnail_url': 'https://example.com/synthetic-thumbnail.jpg', 'min_result_url': None}
else:
    print('unsupported fixture invocation', file=sys.stderr)
    sys.exit(8)
print(json.dumps(result))

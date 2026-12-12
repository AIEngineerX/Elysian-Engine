#!/usr/bin/env python3
"""Heuristic current-tree release scanner; not a secret audit."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

PATTERNS = {
    'personal absolute path': re.compile(r'/(?:Users|home)/[A-Za-z0-9_.-]+/|[A-Za-z]:\\Users\\'),
    'email-like identifier': re.compile(r'[A-Za-z0-9_.+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}'),
    'private key': re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
    'token-like value': re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}|AKIA[A-Z0-9]{16})\b'),
    'credential assignment': re.compile(r'''(?i)["']?(?:api_key|access_token|password|secret)["']?\s*[:=]\s*["'][A-Za-z0-9_+/=-]{16,}["']'''),
}
FORBIDDEN_DIRS = {'__pycache__', 'node_modules', '.venv', 'venv', 'dist', 'build'}
FORBIDDEN_SUFFIXES = {'.pyc', '.pyo', '.whl', '.zip', '.tar', '.gz', '.sqlite', '.db', '.pem', '.key', '.png', '.jpg', '.jpeg', '.webp', '.mp4', '.mov', '.webm'}
ALLOWED_SUFFIXES = {'.py', '.md', '.json', '.txt'}
ALLOWED_NAMES = {'LICENSE', 'NOTICE', '.gitignore'}
# Only these exact reviewed assets are permitted.
REVIEWED_MEDIA = {
    'assets/identity/elysian.webp': '4dbb75a7dbaeaa1ecc984b41c290b41a2e95178ed97fe9bf2dd3d587107d5d16',
    'assets/warden-storm-preview.jpg': 'e19f4e5c9d9a7dfe95d9863cf61212e10382d3e67fc9134177e72acbb23a361e',
}


def scan(root):
    findings = []
    checked = 0
    def walk(folder):
        nonlocal checked
        for path in sorted(folder.iterdir()):
            rel = path.relative_to(root)
            if rel.parts[0] == '.git':
                continue
            if path.is_symlink():
                findings.append({'path': str(rel), 'reason': 'symlink'})
            elif path.is_dir():
                if path.name in FORBIDDEN_DIRS or path.name.endswith('.egg-info'):
                    findings.append({'path': str(rel), 'reason': 'package/build artifact directory'})
                else:
                    walk(path)
            elif path.is_file():
                checked += 1
                if rel.as_posix() in REVIEWED_MEDIA:
                    if path.stat().st_size > 1048576 or hashlib.sha256(path.read_bytes()).hexdigest() != REVIEWED_MEDIA[rel.as_posix()]:
                        findings.append({'path': str(rel), 'reason': 'reviewed media changed'})
                    continue
                if path.name == '.env' or path.name.startswith('.env.') or path.suffix.lower() in FORBIDDEN_SUFFIXES:
                    findings.append({'path': str(rel), 'reason': 'private/media/package artifact'})
                    continue
                if path.suffix not in ALLOWED_SUFFIXES and path.name not in ALLOWED_NAMES:
                    findings.append({'path': str(rel), 'reason': 'unreviewed file type'})
                    continue
                if path.stat().st_size > 1048576:
                    findings.append({'path': str(rel), 'reason': 'oversized source file'})
                    continue
                try:
                    data = path.read_text(encoding='utf-8')
                except UnicodeError:
                    findings.append({'path': str(rel), 'reason': 'non-UTF-8 source'})
                    continue
                for label, pattern in PATTERNS.items():
                    for number, line in enumerate(data.splitlines(), 1):
                        if pattern.search(line):
                            findings.append({'path': str(rel), 'line': number, 'reason': label})
            else:
                findings.append({'path': str(rel), 'reason': 'special filesystem entry'})
    walk(root)
    sheet = 'assets/identity/elysian.webp'
    if (root / 'elysian_engine.py').is_file():
        if not (root / sheet).is_file():
            findings.append({'path': sheet, 'reason': 'missing identity sheet'})
        manifest = root / 'assets/identity/manifest.json'
        if not manifest.is_file():
            findings.append({'path': 'assets/identity/manifest.json', 'reason': 'missing identity manifest'})
    return {'checked_files': checked, 'findings': findings, 'scope': 'current tree except .git; heuristic only, no history or provenance audit'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = p.parse_args()
    try:
        result = scan(args.root.resolve())
    except OSError as exc:
        print('scan error: ' + str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 1 if result['findings'] else 0


if __name__ == '__main__':
    sys.exit(main())

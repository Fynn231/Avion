"""Local-only append-only capture and explicit-note recall. No model or service.

The explicit vault is an owner-selected root, not an OS sandbox. Filesystem
operations below remain anchored to an opened directory and reject symlinks.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import uuid

CAPTURE_PARTS = ('Inbox', 'Avion', 'Captures')
MAX_TEXT_BYTES = 16384
MAX_NOTE_BYTES = 524288
PREFIX = '# Avion capture\n\n'


@contextmanager
def _directory(vault, parts=(), create=False):
    fd = os.open(vault, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in parts:
            if create:
                try:
                    os.mkdir(part, mode=0o700, dir_fd=fd)
                except FileExistsError:
                    pass
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            parent, fd = fd, child
            try:
                if create:
                    # Also commit entries observed from a concurrent creator.
                    os.fsync(parent)
            finally:
                os.close(parent)
        yield fd
    finally:
        os.close(fd)


def _read(fd, name, limit=MAX_NOTE_BYTES):
    opened = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    with os.fdopen(opened, 'rb') as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ValueError('Only regular note files are allowed')
        blob = f.read(limit + 1)
    if len(blob) > limit:
        raise ValueError('Note exceeds the read budget')
    return blob


def capture(vault, text, source, capture_id):
    if not isinstance(capture_id, str) or not re.fullmatch('[0-9a-f]{32}', capture_id):
        raise ValueError('Capture ID must be exactly 32 lowercase hexadecimal characters')
    if not isinstance(source, str) or not re.fullmatch('[A-Za-z0-9_.:-]{1,64}', source):
        raise ValueError('Invalid capture source label')
    if not isinstance(text, str) or not text.strip() or len(text.encode('utf-8')) > MAX_TEXT_BYTES:
        raise ValueError('Capture text must be nonempty and at most 16384 UTF-8 bytes')
    metadata = {'id': capture_id, 'captured_at': datetime.now(timezone.utc).isoformat(),
                'source': source, 'text_sha256': hashlib.sha256(text.encode('utf-8')).hexdigest()}
    blob = (PREFIX + json.dumps(metadata, ensure_ascii=False) + '\n\n' + text).encode('utf-8')
    relative = '/'.join((*CAPTURE_PARTS, capture_id + '.md'))
    leaf = capture_id + '.md'
    with _directory(vault, CAPTURE_PARTS, create=True) as fd:
        temporary = '.pending-' + uuid.uuid4().hex
        pending = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=fd)
        try:
            with os.fdopen(pending, 'wb') as f:
                f.write(blob)
                f.flush()
                os.fsync(f.fileno())
            try:
                os.link(temporary, leaf, src_dir_fd=fd, dst_dir_fd=fd, follow_symlinks=False)
                os.fsync(fd)
            except FileExistsError:
                existing = _read(fd, leaf).decode('utf-8')
                if not existing.startswith(PREFIX):
                    raise ValueError('Existing record is not an Avion capture')
                raw_metadata, stored_text = existing[len(PREFIX):].split('\n\n', 1)
                try:
                    stored = json.loads(raw_metadata)
                except RecursionError:
                    raise ValueError('Capture metadata nesting exceeds the parser budget') from None
                if (not isinstance(stored, dict) or set(stored) != set(metadata)
                        or not all(isinstance(value, str) for value in stored.values())):
                    raise ValueError('Invalid capture metadata')
                recorded_time = datetime.fromisoformat(stored['captured_at'])
                if recorded_time.tzinfo is None or recorded_time.utcoffset() != timezone.utc.utcoffset(recorded_time):
                    raise ValueError('Capture timestamp must be UTC')
                if (stored_text != text or stored.get('source') != source or stored.get('id') != capture_id
                        or stored.get('text_sha256') != metadata['text_sha256']):
                    raise ValueError('Capture ID conflicts with existing content')
                os.fsync(fd)
                return {'note': relative, 'created': False, **stored}
        finally:
            os.unlink(temporary, dir_fd=fd)
    return {'note': relative, 'created': True, **metadata}


def recall(vault, query, notes, limit=5):
    if not isinstance(query, str) or not query.strip() or len(query.encode('utf-8')) > 512:
        raise ValueError('Query must contain 1–512 UTF-8 bytes')
    if type(limit) is not int or not 1 <= limit <= 10:
        raise ValueError('Result limit must be 1–10')
    if not isinstance(notes, (list, tuple)) or not 1 <= len(notes) <= 16:
        raise ValueError('Explicitly select 1–16 note paths')
    selected = []
    for note in notes:
        if (not isinstance(note, str) or '\\' in note or '\x00' in note or note.startswith('/')
                or any(p in ('', '.', '..') or p.startswith('.') for p in note.split('/'))
                or not note.endswith('.md')):
            raise ValueError('Select a relative Markdown path without traversal or hidden components')
        if note not in selected:
            selected.append(note)
    terms = set(re.findall(r'\w+', query.casefold()))
    if not terms:
        raise ValueError('Query must contain searchable terms')
    matches = []
    for note in selected:
        parts = note.split('/')
        with _directory(vault, parts[:-1]) as fd:
            blob = _read(fd, parts[-1])
        lines = blob.decode('utf-8').splitlines()
        digest = hashlib.sha256(blob).hexdigest()
        start = 0
        for boundary in range(len(lines) + 1):
            if boundary < len(lines) and lines[boundary].strip():
                continue
            if boundary > start:
                passage = '\n'.join(lines[start:boundary])
                score = len(terms & set(re.findall(r'\w+', passage.casefold())))
                if score:
                    matches.append({'note': note, 'line_start': start + 1, 'line_end': boundary,
                                    'citation': f'{note}:L{start + 1}-L{boundary}',
                                    'source_sha256': digest, 'excerpt': passage[:900],
                                    'truncated': len(passage) > 900, 'score': score})
            start = boundary + 1
    matches.sort(key=lambda item: (-item['score'], item['note'], item['line_start']))
    return {'query': query, 'selected_notes': selected, 'matches': matches[:limit],
            'matching_passages': len(matches), 'truncated_results': len(matches) > limit,
            'method': 'deterministic lexical matching; selected notes only',
            'message': 'Matching source passages' if matches else 'No matching passages in the explicitly selected notes'}


def main(argv=None):
    import argparse
    import sys
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vault', required=True, type=Path, help='Explicit owner-selected local vault')
    commands = parser.add_subparsers(dest='command', required=True)
    save = commands.add_parser('capture', help='Read text from stdin; create an immutable capture')
    save.add_argument('--id', default=None, help='Stable 32-character operation ID for safe retry')
    save.add_argument('--source', required=True)
    find = commands.add_parser('recall', help='Retrieve cited passages only from explicitly selected notes')
    find.add_argument('--query', required=True)
    find.add_argument('--note', action='append', required=True)
    find.add_argument('--limit', type=int, default=5)
    args = parser.parse_args(argv)
    try:
        if args.command == 'capture':
            result = capture(args.vault, sys.stdin.buffer.read(MAX_TEXT_BYTES + 1).decode('utf-8'), args.source,
                             args.id if args.id is not None else uuid.uuid4().hex)
        else:
            result = recall(args.vault, args.query, args.note, args.limit)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (OSError, ValueError, UnicodeError) as exc:
        print(json.dumps({'error': type(exc).__name__, 'message': str(exc) if isinstance(exc, ValueError)
                          else 'Filesystem operation refused or unavailable'}), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())

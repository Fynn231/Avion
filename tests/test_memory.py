import tempfile
import os
import subprocess
import sys
from pathlib import Path
import unittest
from unittest.mock import patch
import importlib.util

_spec = importlib.util.spec_from_file_location('avion_memory', Path(__file__).resolve().parents[1] / 'scripts/avion_memory.py')
assert _spec is not None and _spec.loader is not None
memory = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(memory)

class CaptureTests(unittest.TestCase):
    def test_retry_synchronizes_published_record_before_acknowledging(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('AVION_TEST_TMPDIR')) as tmp:
            vault = Path(tmp)
            memory.capture(vault, 'Same operation', 'test', '2' * 32)
            seen = []
            real_sync = os.fsync
            def sync(fd):
                seen.append(os.fstat(fd).st_ino)
                return real_sync(fd)
            with patch.object(memory.os, 'fsync', side_effect=sync):
                receipt = memory.capture(vault, 'Same operation', 'test', '2' * 32)
            self.assertFalse(receipt['created'])
            self.assertIn((vault / 'Inbox/Avion/Captures').stat().st_ino, seen,
                          'Retry must commit the visible record before acknowledging it')

    def test_ancestor_entries_are_synchronized_before_publication(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('AVION_TEST_TMPDIR')) as tmp:
            vault = Path(tmp)
            events = []
            real_sync, real_link = os.fsync, os.link
            def sync(fd):
                events.append(('sync', os.fstat(fd).st_ino))
                return real_sync(fd)
            def publish(*args, **kwargs):
                events.append(('publish', 0))
                return real_link(*args, **kwargs)
            with patch.object(memory.os, 'fsync', side_effect=sync), patch.object(memory.os, 'link', side_effect=publish):
                memory.capture(vault, 'Persist all ancestor entries', 'test', '1' * 32)
            before_publication = events[:events.index(('publish', 0))]
            for parent in [vault, vault / 'Inbox', vault / 'Inbox/Avion']:
                self.assertIn(('sync', parent.stat().st_ino), before_publication,
                              'Every ancestor entry must be committed before publication')

    def test_capture_creates_a_durable_note_preserving_exact_text(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('AVION_TEST_TMPDIR')) as tmp:
            vault = Path(tmp)
            result = memory.capture(vault, 'Build Avion toward the full voice-first goal.\nKeep this exact text.\n',
                                    'hermes-desktop', 'a' * 32)
            note = vault / result['note']
            self.assertTrue(note.is_file(), 'capture must actually create the durable note')
            self.assertTrue(note.read_text().endswith('Build Avion toward the full voice-first goal.\nKeep this exact text.\n'))

    def test_retry_is_idempotent_and_conflicting_reuse_preserves_original(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('AVION_TEST_TMPDIR')) as tmp:
            vault = Path(tmp)
            first = memory.capture(vault, 'Original decision', 'desktop', 'b' * 32)
            before = (vault / first['note']).read_bytes()
            try:
                second = memory.capture(vault, 'Original decision', 'desktop', 'b' * 32)
            except FileExistsError:
                self.fail('A repeated capture must return the existing record, not fail')
            self.assertFalse(second['created'])
            self.assertEqual(first['captured_at'], second['captured_at'])
            with self.assertRaises(ValueError):
                memory.capture(vault, 'Changed decision', 'desktop', 'b' * 32)
            self.assertEqual((vault / first['note']).read_bytes(), before)

    def test_capture_refuses_a_symlinked_capture_directory(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('AVION_TEST_TMPDIR')) as tmp:
            base = Path(tmp)
            vault, outside = base / 'vault', base / 'outside'
            vault.mkdir(); outside.mkdir()
            (vault / 'Inbox').symlink_to(outside, target_is_directory=True)
            with self.assertRaises((OSError, ValueError)):
                memory.capture(vault, 'Do not write outside the vault', 'desktop', 'c' * 32)
            self.assertEqual(list(outside.iterdir()), [])

    def test_capture_rejects_invalid_identifiers_and_payloads_before_writing(self):
        cases = [('x', 'desktop', '../escape'), ('', 'desktop', 'd' * 32),
                 ('x' * 20000, 'desktop', 'd' * 32), ('x', 'bad source\n', 'd' * 32)]
        for text, source, capture_id in cases:
            with self.subTest(capture_id=capture_id, size=len(text)), tempfile.TemporaryDirectory(dir=os.environ.get('AVION_TEST_TMPDIR')) as tmp:
                with self.assertRaises(ValueError):
                    memory.capture(Path(tmp), text, source, capture_id)
                self.assertEqual(list(Path(tmp).iterdir()), [])

class RecallTests(unittest.TestCase):
    def test_recall_returns_real_source_lines_and_does_not_modify_the_note(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('AVION_TEST_TMPDIR')) as tmp:
            vault = Path(tmp)
            note = vault / 'Goals.md'
            note.write_text('# Goal\n\nA voice-first assistant with durable memory.\n\nOther material.\n')
            before = note.read_bytes()
            answer = memory.recall(vault, 'voice-first', ['Goals.md'])
            self.assertEqual(len(answer['matches']), 1, 'recall must retrieve actual source evidence')
            match = answer['matches'][0]
            self.assertIn('voice-first', match['excerpt'])
            self.assertEqual(match['line_start'], 3)
            self.assertEqual(match['citation'], 'Goals.md:L3-L3')
            self.assertEqual(note.read_bytes(), before)

    def test_unmatched_query_is_scoped_not_a_claim_about_the_entire_vault(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('AVION_TEST_TMPDIR')) as tmp:
            note = Path(tmp) / 'Selected.md'; note.write_text('Unrelated material')
            answer = memory.recall(Path(tmp), 'missingterm', ['Selected.md'])
            self.assertEqual(answer['matches'], [])
            self.assertIn('explicitly selected notes', answer['message'])

    def test_recall_rejects_traversal_symlinks_and_non_markdown_paths(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('AVION_TEST_TMPDIR')) as tmp:
            base = Path(tmp); outside = base / 'outside.md'; outside.write_text('private')
            vault = base / 'vault'; vault.mkdir(); (vault / 'Link.md').symlink_to(outside)
            for name in ['../outside.md', '/outside.md', '.hidden/Note.md', 'auth.json']:
                with self.subTest(name=name), self.assertRaises(ValueError):
                    memory.recall(vault, 'private', [name])
            with self.assertRaises(OSError):
                memory.recall(vault, 'private', ['Link.md'])

class CommandTests(unittest.TestCase):
    def test_nested_existing_json_returns_structured_failure(self):
        import json
        script = Path(__file__).resolve().parents[1] / 'scripts/avion_memory.py'
        with tempfile.TemporaryDirectory(dir=os.environ.get('AVION_TEST_TMPDIR')) as tmp:
            saved = memory.capture(Path(tmp), 'text', 'test', '4' * 32)
            note = Path(tmp) / saved['note']
            fixture = (memory.PREFIX + '[' * 1500 + '0' + ']' * 1500 + '\n\ntext').encode()
            note.write_bytes(fixture)
            result = subprocess.run([sys.executable, '-B', str(script), '--vault', tmp,
                                     'capture', '--source', 'test', '--id', '4' * 32],
                                    input=b'text', capture_output=True)
            self.assertEqual(result.returncode, 2, 'Nested JSON must fail through the structured CLI boundary')
            self.assertEqual(json.loads(result.stderr)['error'], 'ValueError')
            self.assertEqual(note.read_bytes(), fixture)

    def test_malformed_existing_metadata_returns_structured_failure(self):
        import json
        script = Path(__file__).resolve().parents[1] / 'scripts/avion_memory.py'
        with tempfile.TemporaryDirectory(dir=os.environ.get('AVION_TEST_TMPDIR')) as tmp:
            saved = memory.capture(Path(tmp), 'text', 'test', '3' * 32)
            metadata = {key: saved[key] for key in ['id', 'captured_at', 'source', 'text_sha256']}
            cases = [[], None, 42, 'scalar', {**metadata, 'captured_at': 'invalid'},
                     {**metadata, 'created': True, 'note': '../other.md'}]
            for stored in cases:
                with self.subTest(stored=stored):
                    note = Path(tmp) / saved['note']
                    fixture = (memory.PREFIX + json.dumps(stored) + '\n\ntext').encode()
                    note.write_bytes(fixture)
                    result = subprocess.run([sys.executable, '-B', str(script), '--vault', tmp,
                                             'capture', '--source', 'test', '--id', '3' * 32],
                                            input=b'text', capture_output=True)
                    self.assertEqual(result.returncode, 2, 'Malformed metadata must fail through the structured CLI boundary')
                    self.assertEqual(json.loads(result.stderr)['error'], 'ValueError')
                    self.assertEqual(note.read_bytes(), fixture)

    def test_binary_stdin_preserves_crlf_and_standalone_cr(self):
        import json
        script = Path(__file__).resolve().parents[1] / 'scripts/avion_memory.py'
        supplied = b'first\r\nsecond\rthird\n'
        with tempfile.TemporaryDirectory(dir=os.environ.get('AVION_TEST_TMPDIR')) as tmp:
            bootstrap = 'import sys,runpy;sys.stdin.reconfigure(newline=None);sys.argv=sys.argv[1:];runpy.run_path(sys.argv[0],run_name="__main__")'
            result = subprocess.run([sys.executable, '-B', '-c', bootstrap, str(script), '--vault', tmp,
                                     'capture', '--source', 'test', '--id', 'f' * 32],
                                    input=supplied, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            body = (Path(tmp) / json.loads(result.stdout)['note']).read_bytes().split(b'\n\n', 2)[2]
            self.assertEqual(body, supplied, 'CLI must preserve the supplied newline bytes')

    def test_actual_cli_captures_stdin_then_recalls_the_record(self):
        import json
        script = Path(__file__).resolve().parents[1] / 'scripts/avion_memory.py'
        with tempfile.TemporaryDirectory(dir=os.environ.get('AVION_TEST_TMPDIR')) as tmp:
            base = [sys.executable, '-B', str(script), '--vault', tmp]
            captured = subprocess.run(base + ['capture', '--id', 'e' * 32, '--source', 'test'],
                                      input='Avion remembers the voice-first goal.', text=True, capture_output=True)
            self.assertEqual(captured.returncode, 0, captured.stderr)
            self.assertTrue(captured.stdout.strip(), 'CLI must return the actual capture receipt')
            record = json.loads(captured.stdout)
            recalled = subprocess.run(base + ['recall', '--query', 'voice-first', '--note', record['note']],
                                     text=True, capture_output=True)
            self.assertEqual(recalled.returncode, 0, recalled.stderr)
            self.assertTrue(json.loads(recalled.stdout)['matches'])

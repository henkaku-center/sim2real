import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]/'tools'))
import sesame_state as state
import sesame_mind as sm


def test_settings_recover_last_saved_values_after_truncation(tmp_path):
    settings = sm.Settings(tmp_path)
    settings.update({'host': 'saved-robot.local', 'alone': False, 'live': True})
    path = tmp_path/'config.json'
    path.write_bytes(b'{"host":')
    again = sm.Settings(tmp_path)
    assert again.values['host'] == 'saved-robot.local'
    assert again.values['alone'] is False
    assert again.values['live'] is True
    assert json.loads(path.read_text())['host'] == 'saved-robot.local'
    assert next(tmp_path.glob('config.json.corrupt-*')).read_bytes() == b'{"host":'
    assert path.stat().st_mode & 0o777 == 0o600


def test_library_recovery_keeps_learned_motion(tmp_path):
    path = tmp_path/'library.json'
    library = sm.Library(path)
    library.add('moonwalk_saved', 'successful motion', {'kind': 'axes', 'seconds': 2, 'hz': 1, 'axes': []})
    path.write_bytes(b'')
    assert sm.Library(path).items['moonwalk_saved']['about'] == 'successful motion'


def test_memory_recovers_partial_utf8_tail_and_can_append(tmp_path):
    path = tmp_path/'memory.jsonl'
    original = b'{"text":"first"}\n{"text":"\xe5\x8f'
    path.write_bytes(original)
    memory = sm.Memory(tmp_path)
    memory.add({'text': 'second'})
    assert [x['text'] for x in sm.Memory(tmp_path).lines] == ['first', 'second']
    assert next(tmp_path.glob('memory.jsonl.corrupt-*')).read_bytes() == original


def test_missing_final_newline_does_not_join_next_record(tmp_path):
    path = tmp_path/'memory.jsonl'
    path.write_text('{"text":"first"}')
    memory = sm.Memory(tmp_path)
    memory.add({'text': 'second'})
    assert len(sm.Memory(tmp_path).lines) == 2


def test_interrupted_atomic_replace_preserves_old_file(tmp_path, monkeypatch):
    path = tmp_path/'config.json'
    path.write_text('old data')
    def interrupted(*args):
        raise OSError('simulated interrupted write')
    monkeypatch.setattr(state.os, 'replace', interrupted)
    with pytest.raises(OSError):
        state.atomic_write(path, 'new data')
    assert path.read_text() == 'old data'
    assert list(tmp_path.iterdir()) == [path]


def test_guest_transcriber_does_not_replace_microphone_worker(tmp_path, monkeypatch):
    started, guest_callbacks = [], []
    class Thread:
        def __init__(self, target, args=(), **kwargs):
            self.target, self.args = target, args
        def start(self):
            started.append((self.target, self.args))
    guest = lambda *args: 'guest transcript'
    monkeypatch.setattr(sm.threading, 'Thread', Thread)
    monkeypatch.setattr(sm, 'serve', lambda *args, **kwargs: None)
    monkeypatch.setattr(sm, 'serve_guest', lambda *args, **kwargs: guest_callbacks.append(kwargs['hear']))
    monkeypatch.setattr(sm, 'hearer', lambda *args: guest)
    monkeypatch.setattr(sm, 'think', lambda *args: None)
    monkeypatch.setattr(sm.CONSOLE, 'tee', lambda stream: stream)
    monkeypatch.setattr(sm.signal, 'signal', lambda *args: None)
    assert sm.main(['--mic', '--mic-on-demand', '--serve', '8765', '--state', str(tmp_path),
                    '--whisper-model', 'unused-test-model', '--designer', 'none', '--reflex', 'rules']) == 0
    assert guest_callbacks == [guest]
    assert any(target is sm.hear and len(args) == 3 for target, args in started)
    assert not any(target is guest for target, _ in started)

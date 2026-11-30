import importlib.util
import io
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location('sesame_stt', Path(__file__).parents[1]/'tools/sesame_stt.py')
stt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stt)


@pytest.mark.parametrize('text', ['Wave with your right paw.', '右の手を振って。', 'スイングして',
                                 '右手で high five!', '時々、ﾀﾞﾝｽ！', '360° → café'])
def test_expected_languages(text):
    assert not stt.unexpected_script(text)


@pytest.mark.parametrize('text', ['స్వీన్', 'మిగితేదే ハイ touch', 'دance! دance!'])
def test_observed_wrong_script(text):
    assert stt.unexpected_script(text)


@pytest.mark.parametrize('text,fallback', [('右手を振って', False), ('Wave!', False), ('స్వీన్', True)])
def test_retries_audio_not_garbled_text(tmp_path, monkeypatch, capsys, text, fallback):
    config = tmp_path/'stt.env'
    config.write_text('VOICE_SERVER_URL=https://example.invalid\nVOICE_DEVICE_TOKEN=test-only\n')
    wav = tmp_path/'clip.wav'
    wav.write_bytes(b'original audio')
    monkeypatch.setattr(stt, 'ENV', str(config))
    requests, retries = [], []
    def open_request(request, timeout):
        requests.append(request.data)
        return io.BytesIO(json.dumps({'transcript': text}).encode())
    monkeypatch.setattr(stt.urllib.request, 'urlopen', open_request)
    monkeypatch.setattr(stt, 'local', lambda args: retries.append(args))
    args = ['-f', str(wav), '-l', 'ja', '-bs', '1']
    stt.main(args)
    assert requests == [b'original audio']
    assert retries == ([args] if fallback else [])
    assert capsys.readouterr().out == ('' if fallback else text+'\n')

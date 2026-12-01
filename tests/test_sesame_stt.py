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


@pytest.mark.parametrize('text,rejected', [('右手を振って', False), ('Wave!', False), ('స్వీన్', True)])
def test_cloud_only_output(tmp_path, monkeypatch, capsys, text, rejected):
    config = tmp_path/'stt.env'
    config.write_text('VOICE_SERVER_URL=https://example.invalid\nVOICE_DEVICE_TOKEN=test-only\n')
    wav = tmp_path/'clip.wav'
    wav.write_bytes(b'original audio')
    monkeypatch.setattr(stt, 'ENV', str(config))
    requests = []
    def open_request(request, timeout):
        requests.append(request.data)
        return io.BytesIO(json.dumps({'transcript': text}).encode())
    monkeypatch.setattr(stt.urllib.request, 'urlopen', open_request)
    args = ['-f', str(wav), '-l', 'ja', '-bs', '1']
    assert stt.main(args) == (1 if rejected else 0)
    assert requests == [b'original audio']
    assert capsys.readouterr().out == ('' if rejected else text+'\n')


@pytest.mark.parametrize('failure', ['missing_config','missing_token','missing_audio','timeout','invalid_json','legacy_local_setting'])
def test_failures_never_run_local_recognizer(tmp_path, monkeypatch, capsys, failure):
    import os
    monkeypatch.setattr(os, 'execv', lambda *a: pytest.fail('local recognizer executed'))
    config=tmp_path/'stt.env'
    config.write_text('VOICE_SERVER_URL=https://example.invalid\nVOICE_DEVICE_TOKEN=test-only\n')
    monkeypatch.setattr(stt,'ENV',str(config))
    wav=tmp_path/'clip.wav';wav.write_bytes(b'audio')
    args=['-f',str(wav)]
    if failure=='missing_config':config.unlink()
    if failure=='missing_token':config.write_text('VOICE_SERVER_URL=https://example.invalid\n')
    if failure=='missing_audio':args=[]
    if failure=='legacy_local_setting':config.write_text(config.read_text()+'SESAME_STT=whisper\n')
    def request(*a,**kw):
        if failure=='invalid_json':return io.BytesIO(b'not json')
        raise TimeoutError('offline')
    monkeypatch.setattr(stt.urllib.request,'urlopen',request)
    assert stt.main(args)==1
    output=capsys.readouterr()
    assert output.out=='' and 'no local fallback' in output.err

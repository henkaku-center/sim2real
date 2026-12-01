#!/usr/bin/env python3
"""Cloud-only English/Japanese transcription for the exhibition.

Install as /usr/local/bin/sesame-stt, with whisper-cli symlinked to it and the
legacy command name retained for callers. No local inference is invoked.
Private endpoint settings
remain in /etc/sesame-voice/stt.env. This tool never posts robot commands.
"""
import json
import sys
import time
import unicodedata
import urllib.request

ENV = '/etc/sesame-voice/stt.env'


def unexpected_script(text):
    """A multilingual model's hints are not language restrictions.

    Reject rather than transliterate or invent a command when
    it returns letters outside this installation's English/Japanese languages.
    Symbols, numbers, whitespace and punctuation do not trigger a retry.
    """
    allowed = ('LATIN', 'CJK', 'HIRAGANA', 'KATAKANA', 'IDEOGRAPHIC', 'HALFWIDTH KATAKANA',
               'FULLWIDTH LATIN')
    return any(c.isalpha() and not unicodedata.name(c, '').startswith(allowed) for c in text)


def failed(reason):
    print(f'(sesame-stt) {reason}; cloud-only transcription, no local fallback',
          file=sys.stderr, flush=True)
    return 1


def main(args=None):
    args = sys.argv[1:] if args is None else args
    if '-f' not in args or args.index('-f') + 1 >= len(args):
        return failed('audio file required')
    conf = {}
    try:
        with open(ENV) as source:
            for line in source:
                if '=' in line and not line.lstrip().startswith('#'):
                    key, value = line.strip().split('=', 1)
                    conf[key] = value
    except OSError:
        return failed('cloud configuration unavailable')
    if not conf.get('VOICE_DEVICE_TOKEN') or not conf.get('VOICE_SERVER_URL'):
        return failed('cloud configuration incomplete')
    try:
        with open(args[args.index('-f') + 1], 'rb') as source:
            audio = source.read()
        request = urllib.request.Request(
            conf.get('VOICE_SERVER_URL', '').rstrip('/') + '/transcribe', data=audio,
            headers={'Authorization': 'Bearer ' + conf['VOICE_DEVICE_TOKEN'],
                     'Content-Type': 'audio/wav', 'User-Agent': 'sesame-stt/3-cloud-only'})
        started = time.monotonic()
        with urllib.request.urlopen(request, timeout=float(conf.get('SESAME_STT_TIMEOUT', '8'))) as response:
            text = json.loads(response.read(1_000_000))['transcript']
        if not isinstance(text, str):
            raise ValueError('Invalid transcript')
        if unexpected_script(text):
            return failed('cloud returned unexpected-language text')
        print(f'(sesame-stt) deepgram {time.monotonic() - started:.2f} s', file=sys.stderr, flush=True)
    except Exception as error:
        return failed(f'cloud speech failed ({type(error).__name__})')
    print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())

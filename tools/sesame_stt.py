#!/usr/bin/env python3
"""Pi whisper-cli adapter: cloud English/Japanese, local retry for wrong scripts.

Install as /usr/local/bin/sesame-stt, with whisper-cli symlinked to it and the
original executable preserved as whisper-cli.real. Private endpoint settings
remain in /etc/sesame-voice/stt.env. This tool never posts robot commands.
"""
import json
import os
import sys
import time
import unicodedata
import urllib.request

REAL = '/usr/local/bin/whisper-cli.real'
ENV = '/etc/sesame-voice/stt.env'


def unexpected_script(text):
    """A multilingual model's hints are not language restrictions.

    Retry the audio rather than transliterating or inventing a command when
    it returns letters outside this installation's English/Japanese languages.
    Symbols, numbers, whitespace and punctuation do not trigger a retry.
    """
    allowed = ('LATIN', 'CJK', 'HIRAGANA', 'KATAKANA', 'IDEOGRAPHIC', 'HALFWIDTH KATAKANA',
               'FULLWIDTH LATIN')
    return any(c.isalpha() and not unicodedata.name(c, '').startswith(allowed) for c in text)


def local(args):
    # Retain the caller's model, language and decoding flags. In the exhibition
    # ear the language is ja; English cloud transcripts still take the fast path.
    os.execv(REAL, [REAL, *args])


def main(args=None):
    args = sys.argv[1:] if args is None else args
    if '-f' not in args or args.index('-f') + 1 >= len(args):
        return local(args)
    conf = {}
    try:
        with open(ENV) as source:
            for line in source:
                if '=' in line and not line.lstrip().startswith('#'):
                    key, value = line.strip().split('=', 1)
                    conf[key] = value
    except OSError:
        return local(args)
    if conf.get('SESAME_STT') == 'whisper' or not conf.get('VOICE_DEVICE_TOKEN'):
        return local(args)
    try:
        with open(args[args.index('-f') + 1], 'rb') as source:
            audio = source.read()
        request = urllib.request.Request(
            conf.get('VOICE_SERVER_URL', '').rstrip('/') + '/transcribe', data=audio,
            headers={'Authorization': 'Bearer ' + conf['VOICE_DEVICE_TOKEN'],
                     'Content-Type': 'audio/wav', 'User-Agent': 'sesame-stt/2'})
        started = time.monotonic()
        with urllib.request.urlopen(request, timeout=float(conf.get('SESAME_STT_TIMEOUT', '8'))) as response:
            text = json.loads(response.read(1_000_000))['transcript']
        if not isinstance(text, str):
            raise ValueError('Invalid transcript')
        if unexpected_script(text):
            print('(sesame-stt) cloud returned non-English/Japanese letters; retrying original audio with local whisper',
                  file=sys.stderr, flush=True)
            return local(args)
        print(f'(sesame-stt) deepgram {time.monotonic() - started:.2f} s', file=sys.stderr, flush=True)
    except Exception as error:
        print(f'(sesame-stt) cloud speech failed ({type(error).__name__}); using local whisper',
              file=sys.stderr, flush=True)
        return local(args)
    print(text)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Computer — the Spokbot voice interface relay.

Runs on the house relay host (the same machine that serves the station
dashboard). The kiosk tablets stream short microphone segments here;
this relay:

  * detects configured wake names locally (US-HA-35) by matching the
    configured name list against transcripts of short, energy-gated
    audio windows produced by the local speech-to-text engine
    (faster-whisper). Audio with no wake name is discarded from a
    rolling in-memory window — never written to disk, never sent out.
  * after a wake name, captures one utterance, transcribes it, sends
    the TEXT to the configured assistant endpoint (US-HA-34), and
    synthesizes the reply with the configured speech command.
  * serves per-station state and reply audio to the station page.

Configuration lives in voice_config.json beside this file (created
from voice_config.example.json). The assistant credential, if any,
lives only in that file on this host — never on a tablet, never in
the repository.

Audio format on the wire: raw PCM, 16 kHz, mono, 16-bit little-endian,
posted in segments (nominally 1 second) to POST /voice/audio?station=S
with header X-Wake-Names: Name1,Name2 (the tablet's configured list).
"""
import http.server
import io
import json
import math
import os
import re
import struct
import subprocess
import sys
import threading
import time
import urllib.request
import urllib.error
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(HERE, 'voice_config.json')
EXAMPLE_PATH = os.path.join(HERE, 'voice_config.example.json')
SAMPLE_RATE = 16000
SEGMENT_SECONDS = 1.0


def load_config(path=CONFIG_PATH):
    src = path if os.path.exists(path) else EXAMPLE_PATH
    with open(src, 'r', encoding='utf-8') as f:
        cfg = json.load(f)
    cfg.setdefault('port', 8100)
    cfg.setdefault('wake', {})
    cfg['wake'].setdefault('energy_threshold', 500)
    cfg['wake'].setdefault('window_seconds', 3.0)
    cfg['wake'].setdefault('silence_segments_to_stop', 2)
    cfg['wake'].setdefault('max_utterance_seconds', 15)
    cfg.setdefault('stt', {})
    cfg['stt'].setdefault('model', 'tiny.en')
    cfg.setdefault('assistant', {})
    cfg.setdefault('tts', {})
    return cfg


def parse_names(header_value):
    """'Alpha, Beta ,' -> ['Alpha', 'Beta'] (order kept, empties dropped)."""
    if not header_value:
        return []
    out = []
    for part in header_value.split(','):
        name = part.strip()
        if name and name not in out:
            out.append(name)
    return out


def segment_rms(pcm):
    """Root-mean-square amplitude of a PCM16 segment (0 for empty)."""
    if not pcm:
        return 0.0
    n = len(pcm) // 2
    if n == 0:
        return 0.0
    samples = struct.unpack('<%dh' % n, pcm[: n * 2])
    return math.sqrt(sum(s * s for s in samples) / float(n))


def find_wake_name(text, names):
    """Return the configured name found in text, else None.

    Case-insensitive, word-bounded, so a name embedded in a longer
    word does not fire it, but the name spoken as its own word does.
    """
    if not text:
        return None
    for name in names:
        if not name:
            continue
        pattern = r'\b' + re.escape(name) + r'\b'
        if re.search(pattern, text, flags=re.IGNORECASE):
            return name
    return None


def strip_wake_name(text, name):
    """Remove the first occurrence of the wake name (and any leading
    filler like 'hey') so the assistant hears the request itself."""
    if not text or not name:
        return (text or '').strip()
    pattern = r'^\s*(hey|ok|okay)?\s*' + re.escape(name) + r'\b[\s,.:;-]*'
    out = re.sub(pattern, '', text, count=1, flags=re.IGNORECASE)
    return out.strip() or text.strip()


class AssistantError(Exception):
    pass


def call_assistant(cfg, user_text):
    """Send one user utterance (text) to the configured assistant and
    return its reply text. Raises AssistantError on any failure."""
    a = cfg.get('assistant', {})
    fmt = a.get('format', 'openai')
    base = (a.get('base_url') or '').rstrip('/')
    model = a.get('model') or ''
    persona = a.get('persona') or ''
    key = a.get('api_key') or ''
    if not base or not model:
        raise AssistantError('assistant is not configured (base_url/model missing)')
    if fmt == 'anthropic':
        url = base + '/v1/messages'
        payload = {
            'model': model,
            'max_tokens': 300,
            'system': persona,
            'messages': [{'role': 'user', 'content': user_text}],
        }
        headers = {'Content-Type': 'application/json', 'anthropic-version': '2023-06-01'}
        if key:
            headers['x-api-key'] = key
    elif fmt == 'openai':
        url = base + '/v1/chat/completions'
        payload = {
            'model': model,
            'messages': [
                {'role': 'system', 'content': persona},
                {'role': 'user', 'content': user_text},
            ],
        }
        headers = {'Content-Type': 'application/json'}
        if key:
            headers['Authorization'] = 'Bearer ' + key
    else:
        raise AssistantError('unknown assistant format: %s' % fmt)
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers=headers, method='POST')
    timeout = a.get('timeout_seconds') or 60
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        raise AssistantError('assistant endpoint returned HTTP %s' % e.code)
    except Exception as e:
        raise AssistantError('assistant endpoint unreachable: %s' % str(e)[:160])
    if fmt == 'anthropic':
        parts = [b.get('text', '') for b in data.get('content', []) if b.get('type') == 'text']
        reply = ''.join(parts).strip()
    else:
        choices = data.get('choices') or []
        reply = ''
        if choices:
            reply = (choices[0].get('message') or {}).get('content', '').strip()
    if not reply:
        raise AssistantError('assistant returned an empty reply')
    return reply


def synthesize_speech(cfg, text, out_wav_path):
    """Run the configured TTS command to render text to a WAV file.

    The command is a template with {text_file} and {out_file}
    placeholders. On Windows with no command configured, the bundled
    SAPI script (tts_sapi.ps1) is used. Raises on failure.
    """
    cmd_template = (cfg.get('tts') or {}).get('command') or ''
    if not cmd_template and sys.platform.startswith('win'):
        script = os.path.join(HERE, 'tts_sapi.ps1')
        cmd_template = ('powershell -NoProfile -ExecutionPolicy Bypass '
                        '-File "%s" -TextFile {text_file} -OutFile {out_file}' % script)
    if not cmd_template:
        raise AssistantError('no tts command configured')
    text_path = out_wav_path + '.txt'
    with open(text_path, 'w', encoding='utf-8') as f:
        f.write(text)
    cmd = cmd_template.replace('{text_file}', '"%s"' % text_path).replace(
        '{out_file}', '"%s"' % out_wav_path)
    try:
        proc = subprocess.run(cmd, shell=True, capture_output=True, timeout=60)
    finally:
        try:
            os.unlink(text_path)
        except OSError:
            pass
    if proc.returncode != 0 or not os.path.exists(out_wav_path):
        detail = (proc.stderr or b'').decode('utf-8', 'replace')[:200]
        raise AssistantError('speech synthesis failed: %s' % detail)


class WhisperSTT:
    """faster-whisper, loaded lazily on first use. Audio is passed as
    a float32 numpy array in memory — never written to disk."""

    def __init__(self, model_name):
        self.model_name = model_name
        self._model = None
        self._lock = threading.Lock()

    def _load(self):
        if self._model is None:
            from faster_whisper import WhisperModel
            self._model = WhisperModel(self.model_name, device='cpu',
                                       compute_type='int8')
        return self._model

    def transcribe(self, pcm):
        import numpy as np
        model = self._load()
        n = len(pcm) // 2
        samples = struct.unpack('<%dh' % n, pcm[: n * 2])
        audio = np.array(samples, dtype=np.float32) / 32768.0
        with self._lock:
            segments, _info = model.transcribe(audio, language='en',
                                               beam_size=1, vad_filter=False)
            return ' '.join(s.text.strip() for s in segments).strip()


class StationState:
    """Per-station conversation state machine.

    idle -> (wake name in window) -> listening -> (silence) ->
    thinking -> speaking (reply state served to the page) -> idle.
    Any failure lands in 'error', which the page shows honestly.
    """

    def __init__(self, name):
        self.name = name
        self.mode = 'idle'          # idle|listening|thinking|reply|error
        self.wake_name = None
        self.heard = ''
        self.reply = ''
        self.audio_id = None
        self.error = ''
        self.updated = time.time()
        self.window = bytearray()   # rolling idle audio (memory only)
        self.utterance = bytearray()
        self.silence_run = 0
        self.heard_speech = False
        self.segments_received = 0
        self.last_rms = 0.0
        self.lock = threading.Lock()

    def public(self):
        return {
            'station': self.name,
            'mode': self.mode,
            'wake_name': self.wake_name,
            'heard': self.heard,
            'reply': self.reply,
            'audio_id': self.audio_id,
            'error': self.error,
            'segments_received': self.segments_received,
            'last_rms': round(self.last_rms, 1),
            'updated': self.updated,
        }


class Relay:
    def __init__(self, cfg, stt=None, assistant_fn=None, tts_fn=None):
        self.cfg = cfg
        self.stt = stt if stt is not None else WhisperSTT(cfg['stt']['model'])
        self.assistant_fn = assistant_fn or call_assistant
        self.tts_fn = tts_fn or synthesize_speech
        self.stations = {}
        self.audio_store = {}       # audio_id -> wav bytes (memory only)
        self._audio_seq = 0
        self._lock = threading.Lock()
        self._work_lock = threading.Lock()   # one exchange at a time
        self._queue = []
        self._queue_cv = threading.Condition()
        self._worker = None

    def enqueue_segment(self, station_name, names, pcm):
        """Queue a segment for in-order background processing, so HTTP
        posts from the tablets return immediately even while a wake
        check or an exchange is running."""
        with self._queue_cv:
            self._queue.append((station_name, names, pcm))
            self._queue_cv.notify()
        if self._worker is None or not self._worker.is_alive():
            self._worker = threading.Thread(target=self._worker_loop,
                                            daemon=True)
            self._worker.start()

    def _worker_loop(self):
        while True:
            with self._queue_cv:
                while not self._queue:
                    self._queue_cv.wait()
                station_name, names, pcm = self._queue.pop(0)
            try:
                self.accept_segment(station_name, names, pcm)
            except Exception:
                pass  # a bad segment must never kill the listener

    def station(self, name):
        with self._lock:
            if name not in self.stations:
                self.stations[name] = StationState(name)
            return self.stations[name]

    def accept_segment(self, station_name, names, pcm):
        st = self.station(station_name)
        rms = segment_rms(pcm)
        with st.lock:
            st.segments_received += 1
            st.last_rms = rms
            st.updated = time.time()
            if st.mode == 'idle':
                max_window = int(self.cfg['wake']['window_seconds']
                                 * SAMPLE_RATE * 2)
                st.window.extend(pcm)
                if len(st.window) > max_window:
                    del st.window[: len(st.window) - max_window]
                loud = rms >= self.cfg['wake']['energy_threshold']
                window = bytes(st.window)
                should_check = loud
            elif st.mode == 'listening':
                st.utterance.extend(pcm)
                if rms >= self.cfg['wake']['energy_threshold']:
                    st.heard_speech = True
                    st.silence_run = 0
                else:
                    st.silence_run += 1
                max_utt = int(self.cfg['wake']['max_utterance_seconds']
                              * SAMPLE_RATE * 2)
                done = (st.heard_speech and st.silence_run >=
                        self.cfg['wake']['silence_segments_to_stop'])
                over = len(st.utterance) >= max_utt
                window = None
                should_check = False
            else:
                window = None
                should_check = False
        if st.mode == 'idle' and should_check and names:
            self._check_wake(st, names, window)
        elif st.mode == 'listening' and (done or over):
            self._finish_exchange(st)

    def _check_wake(self, st, names, window_pcm):
        if not self._work_lock.acquire(False):
            return
        try:
            try:
                text = self.stt.transcribe(window_pcm)
            except Exception:
                return  # STT trouble must not fake a wake; stay idle.
            fired = find_wake_name(text, names)
            if not fired:
                return
            with st.lock:
                if st.mode != 'idle':
                    return
                st.mode = 'listening'
                st.wake_name = fired
                st.utterance = bytearray()
                st.silence_run = 0
                st.heard_speech = False
                st.error = ''
                st.updated = time.time()
        finally:
            self._work_lock.release()

    def _finish_exchange(self, st):
        if not self._work_lock.acquire(False):
            return
        try:
            with st.lock:
                st.mode = 'thinking'
                utterance = bytes(st.utterance)
                st.utterance = bytearray()
                wake_name = st.wake_name
                st.updated = time.time()
            try:
                heard_full = self.stt.transcribe(utterance)
                heard = strip_wake_name(heard_full, wake_name)
                if not heard:
                    raise AssistantError('nothing intelligible was heard')
                reply = self.assistant_fn(self.cfg, heard)
                audio_id = self._synthesize(reply)
                with st.lock:
                    st.mode = 'reply'
                    st.heard = heard
                    st.reply = reply
                    st.audio_id = audio_id
                    st.error = ''
                    st.updated = time.time()
            except Exception as e:
                with st.lock:
                    st.mode = 'error'
                    st.error = str(e)[:200]
                    st.heard = locals().get('heard', '')
                    st.updated = time.time()
                # Try to speak the failure too, if synthesis works.
                try:
                    audio_id = self._synthesize(
                        'Sorry, something went wrong: ' + str(e)[:120])
                    with st.lock:
                        st.audio_id = audio_id
                except Exception:
                    pass
            with st.lock:
                # The rolling window must not carry audio from before
                # the exchange into the next idle period, or a stale
                # wake name in it can fire on unrelated later speech.
                st.window = bytearray()
        finally:
            self._work_lock.release()

    def _synthesize(self, text):
        import tempfile
        fd, path = tempfile.mkstemp(suffix='.wav')
        os.close(fd)
        try:
            self.tts_fn(self.cfg, text, path)
            with open(path, 'rb') as f:
                data = f.read()
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass
        with self._lock:
            self._audio_seq += 1
            audio_id = self._audio_seq
            self.audio_store[audio_id] = data
            # Keep only the newest few replies in memory.
            for old in [k for k in self.audio_store if k < audio_id - 4]:
                del self.audio_store[old]
            return audio_id

    def speak(self, station_name, text):
        """Announcement path: synthesize text and put the station in
        the reply state so its page displays and plays it. Also used
        by the live self-check."""
        st = self.station(station_name)
        audio_id = self._synthesize(text)
        with st.lock:
            st.mode = 'reply'
            st.heard = ''
            st.reply = text
            st.audio_id = audio_id
            st.error = ''
            st.updated = time.time()
        return audio_id

    def expire(self, st):
        """Reply/error states return to idle after a display window."""
        with st.lock:
            if st.mode in ('reply', 'error') and time.time() - st.updated > 25:
                st.mode = 'idle'
                st.audio_id = None
                st.window = bytearray()
                st.updated = time.time()


def make_handler(relay):
    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def log_message(self, fmt, *args):
            pass

        def _send(self, status, ctype, data):
            if isinstance(data, str):
                data = data.encode()
            self.send_response(status)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            if self.command != 'HEAD':
                self.wfile.write(data)

        def _route(self):
            import urllib.parse
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            station = (qs.get('station') or ['living'])[0]
            if parsed.path == '/voice/audio' and self.command == 'POST':
                length = int(self.headers.get('Content-Length') or 0)
                pcm = self.rfile.read(length) if length else b''
                names = parse_names(self.headers.get('X-Wake-Names'))
                relay.enqueue_segment(station, names, pcm)
                self._send(200, 'application/json', json.dumps({'ok': True}))
                return
            if parsed.path == '/voice/state':
                st = relay.station(station)
                relay.expire(st)
                self._send(200, 'application/json', json.dumps(st.public()))
                return
            if parsed.path == '/voice/speak' and self.command == 'POST':
                length = int(self.headers.get('Content-Length') or 0)
                body = self.rfile.read(length) if length else b'{}'
                try:
                    text = json.loads(body.decode('utf-8')).get('text', '')
                except Exception:
                    text = ''
                if not text:
                    self._send(400, 'application/json',
                               json.dumps({'error': 'text required'}))
                    return
                try:
                    audio_id = relay.speak(station, text)
                    self._send(200, 'application/json',
                               json.dumps({'ok': True, 'audio_id': audio_id}))
                except Exception as e:
                    self._send(502, 'application/json',
                               json.dumps({'error': str(e)[:200]}))
                return
            if parsed.path == '/voice/tts':
                try:
                    audio_id = int((qs.get('id') or ['0'])[0])
                except ValueError:
                    audio_id = 0
                data = relay.audio_store.get(audio_id)
                if data:
                    self._send(200, 'audio/wav', data)
                else:
                    self._send(404, 'application/json',
                               json.dumps({'error': 'no such audio'}))
                return
            if parsed.path == '/voice/health':
                self._send(200, 'application/json', json.dumps({
                    'ok': True,
                    'stations': sorted(relay.stations.keys()),
                    'stt_model': relay.cfg['stt']['model'],
                    'assistant_format': relay.cfg['assistant'].get('format'),
                    'assistant_model': relay.cfg['assistant'].get('model'),
                }))
                return
            self._send(404, 'application/json', json.dumps({'error': 'not found'}))

        do_GET = _route
        do_POST = _route
        do_HEAD = _route

    return Handler


def main():
    cfg = load_config()
    relay = Relay(cfg)
    # Warm the speech model in the background: the first transcription
    # otherwise pays the model load/download while audio is streaming.
    def _warm():
        try:
            relay.stt._load()
            print('speech model loaded', flush=True)
        except Exception as e:
            print('speech model warm-up failed:', str(e)[:160], flush=True)
    threading.Thread(target=_warm, daemon=True).start()
    server = http.server.ThreadingHTTPServer(('0.0.0.0', cfg['port']),
                                               make_handler(relay))
    print('voice relay on port', cfg['port'], flush=True)
    server.serve_forever()


if __name__ == '__main__':
    main()

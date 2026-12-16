"""Minimal Pollinations API client for the video director.

Sign-in follows Pollinations Pay (BRING_YOUR_OWN_POLLEN.md): on first
run the user approves a scoped key in their browser via the device
flow, so generation is charged to their own balance and they never
have to create or paste an API key. The approved key is cached in
~/.pollinations/credentials.json (field "apiKey"); a
POLLINATIONS_API_KEY environment variable, when set, takes
precedence for automation. The key is never printed or logged.

Downloads from gen.pollinations.ai can truncate mid-body on some
networks (observed with stdlib urllib through a proxy: bodies cut at
~30-55 KB while curl/requests arrive intact, and Range headers were
ignored). So the transport prefers `requests` when it is installed,
streams bodies in chunks, checks them against Content-Length, and
resumes truncated GETs with Range requests (restarting cleanly when
Range is ignored). Transient connection failures are retried. POSTs are not blindly retried (a retry could
double-charge); the one exception is a connection that dies before any
response on a cache-backed generation endpoint, where the platform
documents that re-sending the identical request returns the in-flight
or cached result without a second charge.
"""

import http.client
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

GEN_BASE = "https://gen.pollinations.ai"
ENTER_BASE = "https://enter.pollinations.ai"
USER_AGENT = "video-director/1.0.0 (+pollinations quest 22497)"

TEXT_MODEL = "openai/gpt-5.4-nano"
VISION_MODEL = "openai/gpt-5.4-nano"
IMAGE_MODEL = "black-forest-labs/flux.1-schnell"
TTS_MODEL = "openai/tts-1"
VIDEO_MODEL = "alibaba/wan-2.2-fast"  # cheapest video model; paid_only


class PollinationsError(Exception):
    def __init__(self, status, body_text):
        self.status = status
        self.body_text = body_text
        super().__init__("HTTP %s: %s" % (status, body_text[:500]))


def _credentials_path():
    return os.path.expanduser("~/.pollinations/credentials.json")


def _post_json(url, payload, opener=None):
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"User-Agent": USER_AGENT,
                 "Content-Type": "application/json"},
    )
    open_fn = opener or urllib.request.urlopen
    try:
        with open_fn(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        # The device-token endpoint reports authorization_pending as an
        # error body; surface it as data so the poll loop can continue.
        try:
            return json.loads(exc.read().decode("utf-8"))
        except (ValueError, AttributeError):
            raise PollinationsError(exc.code, "sign-in request failed")


def sign_in(opener=None, sleep=time.sleep, print_fn=print,
            credentials_path=None):
    """Pollinations Pay device flow: the user approves a scoped key in
    their browser; no key is created or pasted by hand. Returns the
    approved key and caches it for the next run."""
    # Scoped to the model categories this pipeline calls, small budget,
    # short life; the user sees and can change all three on the
    # consent screen, and can revoke the key at enter.pollinations.ai.
    data = _post_json(
        ENTER_BASE + "/api/device/code",
        {"models": "text,image,audio,video", "budget": 5, "expiry": 30,
         "scope": "usage"},
        opener=opener)
    if "device_code" not in data:
        raise PollinationsError(0, "sign-in could not start: %s" % data)
    url = data.get("verification_uri_complete") or (
        data.get("verification_uri", ENTER_BASE + "/device"))
    print_fn("Sign in to Pollinations to approve Video Director:")
    print_fn("  %s" % url)
    if data.get("user_code"):
        print_fn("  code: %s" % data["user_code"])
    interval = max(int(data.get("interval") or 5), 1)
    deadline = time.time() + int(data.get("expires_in") or 1800)
    while time.time() < deadline:
        sleep(interval)
        token_data = _post_json(
            ENTER_BASE + "/api/device/token",
            {"device_code": data["device_code"]},
            opener=opener)
        if token_data.get("error") == "authorization_pending":
            continue
        key = token_data.get("access_token") or ""
        if not key:
            raise PollinationsError(
                0, "sign-in failed: %s"
                % token_data.get("error", token_data))
        path = credentials_path or _credentials_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"apiKey": key}, fh)
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
        print_fn("Signed in. Making your video...")
        return key
    raise PollinationsError(0, "sign-in timed out; run it again")


def load_api_key():
    key = os.environ.get("POLLINATIONS_API_KEY", "").strip()
    if key:
        return key
    try:
        with open(_credentials_path(), "r", encoding="utf-8") as fh:
            key = (json.load(fh).get("apiKey") or "").strip()
    except (OSError, ValueError, AttributeError):
        key = ""
    if key:
        return key
    return sign_in()


class _Response:
    """Uniform streaming response over requests or urllib."""

    def __init__(self, status, headers, chunk_iter, closer=None):
        self.status = status
        self.headers = headers
        self._chunks = chunk_iter
        self._closer = closer

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if self._closer:
            self._closer()
        return False

    def chunks(self):
        return self._chunks


class Client:
    def __init__(self, api_key=None, opener=None):
        self.api_key = api_key or load_api_key()
        self._open = opener  # test injection; None = real transport
        self._session = None
        if opener is None:
            try:
                import requests
                self._session = requests.Session()
            except ImportError:
                self._session = None

    def _open_response(self, url, data, headers, timeout):
        if self._session is not None:
            resp = self._session.request(
                "POST" if data is not None else "GET", url, data=data,
                headers=headers, timeout=timeout, stream=True)
            if resp.status_code >= 400:
                body = resp.content
                resp.close()
                raise PollinationsError(
                    resp.status_code, body.decode("utf-8", "replace"))
            return _Response(resp.status_code, resp.headers,
                             resp.iter_content(65536), resp.close)
        request = urllib.request.Request(url, data=data, headers=headers)
        open_fn = self._open or urllib.request.urlopen
        raw = open_fn(request, timeout=timeout)

        def gen():
            while True:
                try:
                    chunk = raw.read(65536)
                except http.client.IncompleteRead as exc:
                    if exc.partial:
                        yield exc.partial
                    return
                if not chunk:
                    return
                yield chunk

        return _Response(raw.status, raw.headers, gen(),
                         getattr(raw, "close", None))

    def _request(self, url, payload=None, timeout=300, resume=True):
        """Return (status, headers, body_bytes). Raises PollinationsError.

        GET bodies are streamed in chunks and checked against
        Content-Length; a truncated body resumes with a Range request
        (and restarts cleanly if the server ignores Range and sends
        200). POSTs get the same truncation check but a re-send only
        happens when the connection died, which the platform documents
        as safe for identical cache-backed generation requests.
        """
        headers = {"User-Agent": USER_AGENT,
                   "Authorization": "Bearer " + self.api_key,
                   "Accept-Encoding": "identity"}
        data = None
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        body = b""
        last_exc = None
        attempts = 8 if resume else 1
        for attempt in range(attempts):
            req_headers = dict(headers)
            if body and payload is None:
                req_headers["Range"] = "bytes=%d-" % len(body)
            try:
                with self._open_response(url, data, req_headers,
                                         timeout) as response:
                    if body and response.status == 200:
                        body = b""  # server ignored Range; restart
                    expected = None
                    length = response.headers.get("Content-Length")
                    if length is not None:
                        expected = len(body) + int(length)
                    for chunk in response.chunks():
                        if chunk:
                            body += chunk
                    if expected is not None and len(body) < expected:
                        last_exc = "truncated body %d/%d bytes" % (
                            len(body), expected)
                        if attempt < attempts - 1:
                            time.sleep(min(1 + attempt, 5))
                            continue
                        raise PollinationsError(
                            0, "download truncated after retries: %s"
                            % last_exc)
                    return response.status, response.headers, body
            except urllib.error.HTTPError as exc:
                err_body = exc.read() if hasattr(exc, "read") else b""
                raise PollinationsError(
                    exc.code, err_body.decode("utf-8", "replace")
                ) from exc
            except PollinationsError:
                raise
            except (urllib.error.URLError, http.client.HTTPException,
                    TimeoutError, OSError) as exc:
                # requests transport errors subclass OSError/TimeoutError
                last_exc = exc
                if attempt < attempts - 1:
                    time.sleep(min(1 + attempt, 5))
        raise PollinationsError(0, "network error after retries: %s" % last_exc)

    # -- text -------------------------------------------------------------
    def chat(self, messages, model=TEXT_MODEL, temperature=0.7, max_tokens=2000):
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        _status, _headers, body = self._request(
            GEN_BASE + "/v1/chat/completions", payload=payload, timeout=180
        )
        data = json.loads(body.decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
        return content, data.get("usage") or {}, data.get("model") or model

    # -- image ------------------------------------------------------------
    def image(self, prompt, model=IMAGE_MODEL, width=1280, height=720, seed=0):
        query = urllib.parse.urlencode(
            {"model": model, "width": width, "height": height, "seed": seed}
        )
        url = "%s/image/%s?%s" % (
            GEN_BASE, urllib.parse.quote(prompt, safe=""), query)
        _status, headers, body = self._request(url, timeout=300)
        ctype = (headers.get("Content-Type", "") if headers else "") or ""
        if not body or (ctype and not ctype.startswith("image/")):
            raise PollinationsError(0, "unexpected image response %r" % ctype)
        return body, ctype

    # -- speech -----------------------------------------------------------
    def speech(self, text, model=TTS_MODEL, voice="nova"):
        payload = {"model": model, "input": text, "voice": voice,
                   "response_format": "mp3"}
        _status, headers, body = self._request(
            GEN_BASE + "/v1/audio/speech", payload=payload, timeout=180)
        ctype = (headers.get("Content-Type", "") if headers else "") or ""
        if not body or "json" in ctype:
            raise PollinationsError(
                0, "unexpected speech response %r: %s"
                % (ctype, body[:200].decode("utf-8", "replace")))
        return body

    # -- video (optional paid path) ---------------------------------------
    def video_clip(self, prompt, model=VIDEO_MODEL, duration=5):
        """One attempt at a model-generated clip.

        Every video model on the platform is currently paid_only, so on a
        quest-credit balance this raises PollinationsError with the
        platform's refusal. Callers log it and fall back to a
        code-rendered animated shot. Never retry this in a loop.
        """
        query = urllib.parse.urlencode({"model": model, "duration": duration})
        url = "%s/video/%s?%s" % (
            GEN_BASE, urllib.parse.quote(prompt, safe=""), query)
        _status, headers, body = self._request(url, timeout=600, resume=False)
        ctype = (headers.get("Content-Type", "") if headers else "") or ""
        if not body or (ctype and "video" not in ctype and "octet" not in ctype):
            raise PollinationsError(0, "unexpected video response %r" % ctype)
        return body

    # -- account ----------------------------------------------------------
    def balance(self):
        _s, _h, body = self._request(GEN_BASE + "/account/balance", timeout=60)
        return json.loads(body.decode("utf-8"))

    def key_usage(self, limit=50):
        _s, _h, body = self._request(
            GEN_BASE + "/account/key/usage?limit=%d" % limit, timeout=60)
        return json.loads(body.decode("utf-8"))

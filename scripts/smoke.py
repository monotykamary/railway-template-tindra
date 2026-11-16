#!/usr/bin/env python3
"""Unvalidated owned-disposable API fixture; no native-log or release claim.
Requires verified HTTPS BASE_URL, TINDRA_EMAIL, TINDRA_PASSWORD,
TINDRA_STATE_FILE (private directory outside exported evidence), SMOKE_PHASE.
Only boot may seed. Upgrade/redeploy retain original session/account/project.
"""
import base64
import hashlib
import hmac
import http.cookiejar
import json
import os
from pathlib import Path
import ssl
import struct
import time
import urllib.error
import urllib.request
import uuid


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def main():
    base = os.environ['BASE_URL'].rstrip('/')
    if not base.startswith('https://'):
        raise RuntimeError('verified HTTPS required')
    path = Path(os.environ['TINDRA_STATE_FILE'])
    phase = os.environ.get('SMOKE_PHASE', 'boot')
    if phase not in ('boot', 'upgrade', 'redeploy'):
        raise RuntimeError('unknown phase')
    if path.parent.stat().st_mode & 0o077:
        raise RuntimeError('state parent must be private')
    if path.exists():
        if path.is_symlink() or path.stat().st_mode & 0o077:
            raise RuntimeError('unsafe state file')
        state = json.loads(path.read_text())
        if state['origin'] != base:
            raise RuntimeError('origin changed; refusing session disclosure')
    else:
        if phase != 'boot':
            raise RuntimeError('original state missing; refusing reseed')
        state = {'origin': base, 'nonce': uuid.uuid4().hex}
    jar = http.cookiejar.CookieJar()
    tls = urllib.request.HTTPSHandler(context=ssl.create_default_context())
    client = urllib.request.build_opener(NoRedirect(), tls, urllib.request.HTTPCookieProcessor(jar))
    anonymous = urllib.request.build_opener(NoRedirect(), urllib.request.HTTPSHandler(context=ssl.create_default_context()))

    def save():
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'w') as output:
            json.dump(state, output)

    def request(method, route, body=None, auth=True, expected=(200,)):
        headers = {'Content-Type': 'application/json', 'Origin': base}
        if auth and state.get('session'):
            headers['Cookie'] = 'tindra_session=' + state['session']
        req = urllib.request.Request(base + route, method=method, headers=headers,
                data=None if body is None else json.dumps(body).encode())
        try:
            response = (client if auth else anonymous).open(req, timeout=20)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            raw = response.read(4194305)
            if len(raw) > 4194304 or response.code not in expected:
                raise RuntimeError('unexpected status: ' + method + ' ' + route + ' ' + str(response.code))
            if auth and response.code < 300:
                for cookie in jar:
                    if cookie.name == 'tindra_session':
                        if not cookie.secure or not cookie.has_nonstandard_attr('HttpOnly'):
                            raise RuntimeError('insecure session cookie')
                        state['session'] = cookie.value
            return json.loads(raw) if raw and response.headers.get('Content-Type', '').startswith('application/json') else None

    request('GET', '/healthz', auth=False)
    request('GET', '/api/projects', auth=False, expected=(401,))
    request('POST', '/api/auth/login', {'email': os.environ['TINDRA_EMAIL'],
            'password': 'invalid-' + state['nonce']}, auth=False, expected=(401,))
    if 'session' not in state:
        login = request('POST', '/api/auth/login', {'email': os.environ['TINDRA_EMAIL'],
                        'password': os.environ['TINDRA_PASSWORD']})
        if login and login.get('mfa_required'):
            raise RuntimeError('cannot adopt an already-enrolled account')
        if not state.get('session'):
            raise RuntimeError('login did not establish session')
        secret = request('POST', '/api/auth/mfa/setup', {})['secret']
        key = base64.b32decode(secret + '=' * (-len(secret) % 8))
        digest = hmac.new(key, struct.pack('>Q', int(time.time()) // 30), hashlib.sha1).digest()
        offset = digest[-1] & 15
        number = (struct.unpack('>I', digest[offset:offset + 4])[0] & 0x7fffffff) % 1000000
        request('POST', '/api/auth/mfa/confirm', {'code': str(number).zfill(6)})
        state['mfa_enrolled'] = True
        save()
    me = request('GET', '/api/me')
    identity = {key: me[key] for key in ('id', 'email', 'name')}
    if 'account' in state and state['account'] != identity:
        raise RuntimeError('original account changed')
    state['account'] = identity
    save()
    if 'project' not in state:
        if phase != 'boot':
            raise RuntimeError('original project missing; refusing reseed')
        project = request('POST', '/api/projects', {'name': 'Retained ' + state['nonce'],
                          'slug': 'retained-' + state['nonce']}, expected=(201,))
        state['project'] = {key: project[key] for key in ('id', 'name', 'slug', 'public_key')}
        save()
        project = request('PATCH', '/api/projects/' + project['id'],
                          {'name': project['name'] + ' updated', 'slug': project['slug']})
        state['project'] = {key: project[key] for key in ('id', 'name', 'slug', 'public_key')}
        save()
    def check_original():
        matches = [p for p in request('GET', '/api/projects') if p['id'] == state['project']['id']]
        if len(matches) != 1 or any(matches[0][k] != v for k, v in state['project'].items()):
            raise RuntimeError('original project changed')
    check_original()
    temporary = request('POST', '/api/projects', {'name': 'Delete fixture',
                        'slug': 'delete-' + uuid.uuid4().hex}, expected=(201,))
    request('DELETE', '/api/projects/' + temporary['id'], expected=(200, 204))
    if any(p['id'] == temporary['id'] for p in request('GET', '/api/projects')):
        raise RuntimeError('delete did not persist')
    check_original()
    print(json.dumps({'phase': phase, 'account_id': state['account']['id'],
          'project_id': state['project']['id'], 'crud': True, 'negative_auth': True,
          'original_session_retained': True, 'native_logs_verified': False, 'release_ready': False}))


if __name__ == '__main__':
    main()

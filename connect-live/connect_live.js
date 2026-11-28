/* LogicDrum Connect live client. Public endpoint only; token lives in sessionStorage. */
(function (root) {
  'use strict';

  var BASE = 'https://manarat-live-api-651293634217.us-central1.run.app';

  async function call(path, body, withToken) {
    var headers = { 'Content-Type': 'application/json' };
    if (withToken) {
      var t = root.sessionStorage && root.sessionStorage.getItem('ld_connect_token');
      if (t) headers.Authorization = 'Bearer ' + t;
    }
    var payload = body || {};
    if (withToken && !payload.token) {
      payload.token = (root.sessionStorage && root.sessionStorage.getItem('ld_connect_token')) || '';
    }
    try {
      var res = await fetch(BASE + path, {
        method: body ? 'POST' : 'GET',
        headers: headers,
        body: body ? JSON.stringify(payload) : undefined
      });
      var data = {};
      try { data = await res.json(); } catch (e) { data = {}; }
      return { ok: res.ok, status: res.status, data: data,
               error: res.ok ? null : (data.error || 'request_failed') };
    } catch (e) {
      return { ok: false, status: 0, error: 'network_error' };
    }
  }

  async function register(email, password, workspace) {
    var r = await call('/connect/register', { email: email, password: password,
      workspace: workspace || email.split('@')[0] }, false);
    if (r.ok && r.data.token && root.sessionStorage) {
      root.sessionStorage.setItem('ld_connect_token', r.data.token);
    }
    return r;
  }

  async function login(email, password) {
    var r = await call('/connect/login', { email: email, password: password }, false);
    if (r.ok && r.data.token && root.sessionStorage) {
      root.sessionStorage.setItem('ld_connect_token', r.data.token);
    }
    return r;
  }

  function token() {
    return (root.sessionStorage && root.sessionStorage.getItem('ld_connect_token')) || '';
  }

  async function message(to, text) {
    return call('/connect/message', { token: token(), to: to, text: text }, true);
  }

  async function messages() {
    var t = token();
    return call('/connect/messages?token=' + encodeURIComponent(t), null, true);
  }

  function logout() {
    if (root.sessionStorage) root.sessionStorage.removeItem('ld_connect_token');
  }

  root.ConnectClient = { register: register, login: login, message: message,
                         messages: messages, token: token, logout: logout, base: BASE };
})(typeof globalThis !== 'undefined' ? globalThis : this);

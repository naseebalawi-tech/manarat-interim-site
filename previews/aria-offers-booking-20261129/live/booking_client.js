/* Booking client shared by browser and Node tests. No secrets, no PII logging. */
(function (root) {
  'use strict';

  function endpoint() {
    var cfg = root.FRONT_DESK_CONFIG || {};
    return typeof cfg.bookingEndpoint === 'string' ? cfg.bookingEndpoint.trim() : '';
  }

  function clean(payload) {
    if (!payload || typeof payload !== 'object') return null;
    var name = typeof payload.name === 'string' ? payload.name.trim().slice(0, 120) : '';
    if (!name || !/^\d{4}-\d{2}-\d{2}$/.test(payload.date || '')) return null;
    if (['09:00', '10:30'].indexOf(payload.time) === -1) return null;
    return {
      zone: payload.zone || 'Asia/Dubai',
      service: payload.service || 'ai-reply',
      date: payload.date,
      time: payload.time,
      name: name,
      lang: payload.lang === 'ar' ? 'ar' : 'en'
    };
  }

  async function submitBooking(payload, fetchImpl) {
    var body = clean(payload);
    if (!body) return { ok: false, status: 0, error: 'invalid_input' };
    var url = endpoint();
    if (!url) return { ok: false, status: 0, error: 'endpoint_not_configured', mode: 'local_demo' };
    var fn = fetchImpl || (typeof fetch === 'function' ? fetch : null);
    if (!fn) return { ok: false, status: 0, error: 'fetch_unavailable' };
    var res;
    try {
      res = await fn(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      });
    } catch (e) {
      return { ok: false, status: 0, error: 'network_error' };
    }
    var data = {};
    try { data = await res.json(); } catch (e) { data = {}; }
    return { ok: res.status === 201, status: res.status, data: data,
             error: res.status === 201 ? null : (data.error || 'request_failed') };
  }

  root.FrontDeskClient = { endpoint: endpoint, clean: clean, submitBooking: submitBooking };
})(typeof globalThis !== 'undefined' ? globalThis : this);

if (typeof module !== 'undefined' && module.exports) {
  module.exports = globalThis.FrontDeskClient;
}

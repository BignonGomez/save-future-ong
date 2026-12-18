/* ==========================================================================
   SAVE FUTURE ONG — Gestion du consentement aux cookies
   --------------------------------------------------------------------------
   - Aucun traceur non nécessaire n'est chargé avant le consentement.
   - « Tout refuser » est aussi accessible que « Tout accepter ».
   - Le choix est conservé 6 mois (stockage local « sf_consent »), puis redemandé.
   - Le lien « Gérer les cookies » (pied de page) permet de changer d'avis.

   Charger un script seulement après consentement :
     <script type="text/plain" data-consent="analytics" src="https://…"></script>
   Catégories : "analytics" (mesure d'audience), "external" (contenus tiers).

   API : window.SFConsent.has('analytics'), .get(), .open(), .set({...})
   Événement : document.addEventListener('sf:consent', e => e.detail)
   ========================================================================== */
(function () {
  'use strict';

  var KEY = 'sf_consent';
  var VERSION = 1;
  var MAX_AGE_DAYS = 182; // ≈ 6 mois
  var CATEGORIES = ['analytics', 'external'];

  var banner = document.querySelector('[data-cookie-banner]');
  var modal = document.querySelector('[data-cookie-modal]');
  var form = document.querySelector('[data-cookie-form]');

  function read() {
    try {
      var c = JSON.parse(localStorage.getItem(KEY));
      if (!c || c.v !== VERSION) return null;
      if ((Date.now() - c.ts) / 86400000 > MAX_AGE_DAYS) return null;
      return c;
    } catch (e) { return null; }
  }

  var current = read();

  function write(choices) {
    var previous = current;
    current = { v: VERSION, ts: Date.now() };
    CATEGORIES.forEach(function (k) { current[k] = !!choices[k]; });
    try { localStorage.setItem(KEY, JSON.stringify(current)); } catch (e) { /* navigation privée */ }
    hideBanner();
    // Retrait d'un consentement déjà donné : on recharge pour décharger les scripts tiers.
    var withdrawn = previous && CATEGORIES.some(function (k) { return previous[k] && !current[k]; });
    if (withdrawn) { window.location.reload(); return; }
    apply();
  }

  function has(cat) { return !!(current && current[cat]); }

  function apply() {
    // Active les scripts en attente
    var scripts = document.querySelectorAll('script[type="text/plain"][data-consent]');
    Array.prototype.forEach.call(scripts, function (old) {
      if (!has(old.getAttribute('data-consent'))) return;
      var s = document.createElement('script');
      Array.prototype.forEach.call(old.attributes, function (a) {
        if (a.name !== 'type' && a.name !== 'data-consent') s.setAttribute(a.name, a.value);
      });
      s.text = old.text;
      old.parentNode.replaceChild(s, old);
    });
    document.dispatchEvent(new CustomEvent('sf:consent', { detail: current }));
  }

  function showBanner() { if (banner) banner.hidden = false; }
  function hideBanner() { if (banner) banner.hidden = true; }

  function open() {
    if (!modal) return;
    CATEGORIES.forEach(function (k) {
      if (form.elements[k]) form.elements[k].checked = has(k);
    });
    if (typeof modal.showModal === 'function') modal.showModal();
    else modal.setAttribute('open', '');
  }
  function close() {
    if (!modal) return;
    if (typeof modal.close === 'function') modal.close(); else modal.removeAttribute('open');
  }

  function all(value) {
    var o = {};
    CATEGORIES.forEach(function (k) { o[k] = value; });
    return o;
  }

  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-cookie-accept],[data-cookie-reject],[data-cookie-save],[data-cookie-open]');
    if (!t) return;
    if (t.hasAttribute('data-cookie-open')) { e.preventDefault(); open(); return; }
    if (t.hasAttribute('data-cookie-accept')) write(all(true));
    else if (t.hasAttribute('data-cookie-reject')) write(all(false));
    else if (t.hasAttribute('data-cookie-save')) {
      var o = {};
      CATEGORIES.forEach(function (k) { o[k] = form.elements[k] && form.elements[k].checked; });
      write(o);
    }
    close();
  });

  window.SFConsent = {
    get: function () { return current; },
    has: has,
    open: open,
    set: function (choices) { write(choices); }
  };

  if (current) apply(); else showBanner();
})();

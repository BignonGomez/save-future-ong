/* ==========================================================================
   SAVE FUTURE ONG — Interactions
   1. Menu principal          6. Galerie (visionneuse)
   2. Carrousel               7. Partage d'article
   3. Formulaire de don       8. Recherche
   4. Formulaires génériques  9. Contenus externes (carte) & résumé cookies
   5. Filtres (projets, actualités)
   ========================================================================== */
(function () {
  'use strict';

  /* ---------- Configuration ---------- */
  var CONFIG = {
    currency: 'F CFA',
    minAmount: 500,
    /*
     * MODE MAQUETTE : true = les formulaires et le don sont simulés (rien n'est envoyé).
     * Mettre false une fois les points d'intégration ci-dessous configurés.
     */
    demo: true,
    /*
     * Envoi des formulaires (contact, bénévolat, lettre d'information).
     * Ex. service Formspree / Getform / votre API : 'https://formspree.io/f/xxxxxx'
     */
    formEndpoint: '',
    /*
     * Paiement des dons : brancher le prestataire (FedaPay, CinetPay, KkiaPay, Stripe…).
     * Reçoit les données du don, renvoie une Promise. Exemple :
     *   return fetch('/api/dons', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(don) })
     *     .then(function (r) { if (!r.ok) throw new Error(); return r.json(); })
     *     .then(function (res) { window.location.href = res.payment_url; });
     */
    processDonation: null
  };

  var $ = function (sel, ctx) { return (ctx || document).querySelector(sel); };
  var $$ = function (sel, ctx) { return Array.prototype.slice.call((ctx || document).querySelectorAll(sel)); };
  var formatAmount = function (n) {
    return Number(n).toLocaleString('fr-FR').replace(/\u202f|\u00a0/g, ' ') + ' ' + CONFIG.currency;
  };
  var params = new URLSearchParams(window.location.search);

  /* ======================================================================
     1. MENU
     ====================================================================== */
  var nav = $('#nav-principale');
  var openBtn = $('[data-menu-open]');
  var backdrop = $('.nav-backdrop');
  var mqMobile = window.matchMedia('(max-width: 1180px)');

  if (nav && openBtn) {
    var closeSubmenus = function (except) {
      $$('.nav__item.is-open').forEach(function (item) {
        if (item === except) return;
        item.classList.remove('is-open');
        var b = $('.nav__link', item);
        if (b) b.setAttribute('aria-expanded', 'false');
      });
    };

    $$('.nav__item > button.nav__link').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var item = btn.parentElement;
        var willOpen = !item.classList.contains('is-open');
        closeSubmenus(item);
        item.classList.toggle('is-open', willOpen);
        btn.setAttribute('aria-expanded', String(willOpen));
      });
    });

    var setMenu = function (open) {
      nav.classList.toggle('is-open', open);
      document.body.classList.toggle('menu-open', open);
      openBtn.setAttribute('aria-expanded', String(open));
      backdrop.hidden = !open;
      if (open) { var first = $('.nav__link', nav); if (first) first.focus(); }
      else closeSubmenus();
    };

    openBtn.addEventListener('click', function () { setMenu(true); });
    $$('[data-menu-close]').forEach(function (el) {
      el.addEventListener('click', function () { setMenu(false); openBtn.focus(); });
    });
    $$('a', nav).forEach(function (a) {
      a.addEventListener('click', function () { if (mqMobile.matches) setMenu(false); else closeSubmenus(); });
    });
    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape') return;
      if (nav.classList.contains('is-open')) { setMenu(false); openBtn.focus(); }
      else {
        var open = $('.nav__item.is-open');
        if (open) { closeSubmenus(); $('.nav__link', open).focus(); }
      }
    });
    document.addEventListener('click', function (e) {
      if (!mqMobile.matches && !nav.contains(e.target)) closeSubmenus();
    });
    mqMobile.addEventListener('change', function () { setMenu(false); });
  }

  // Menu fixé en haut (fond bleu) dès qu'on a défilé au-delà de sa hauteur
  var siteHeader = $('[data-site-header]');
  if (siteHeader) {
    var headerH = 0;
    var measure = function () {
      if (siteHeader.classList.contains('is-fixed')) return;
      headerH = siteHeader.offsetHeight;
      document.documentElement.style.setProperty('--header-h', headerH + 'px');
    };
    var onScroll = function () {
      var fixed = window.scrollY > headerH;
      if (fixed !== siteHeader.classList.contains('is-fixed')) {
        siteHeader.classList.toggle('is-fixed', fixed);
        if (!fixed) measure();
      }
    };
    measure();
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', function () {
      var was = siteHeader.classList.contains('is-fixed');
      siteHeader.classList.remove('is-fixed'); measure();
      siteHeader.classList.toggle('is-fixed', was); onScroll();
    });
    window.addEventListener('load', function () { if (!siteHeader.classList.contains('is-fixed')) measure(); });
  }

  /* ======================================================================
     2. CARROUSEL
     ====================================================================== */
  $$('[data-slider]').forEach(function (slider) {
    var slides = $$('.slide', slider);
    var prev = $('[data-prev]', slider);
    var next = $('[data-next]', slider);
    var current = $('[data-current]', slider);
    var index = 0;
    $('[data-total]', slider).textContent = slides.length;

    function show(i) {
      index = Math.max(0, Math.min(slides.length - 1, i));
      slides.forEach(function (s, k) {
        s.classList.toggle('is-active', k === index);
        s.hidden = k !== index;
      });
      current.textContent = index + 1;
      prev.disabled = index === 0;
      next.disabled = index === slides.length - 1;
    }
    prev.addEventListener('click', function () { show(index - 1); });
    next.addEventListener('click', function () { show(index + 1); });

    var startX = null;
    slider.addEventListener('touchstart', function (e) { startX = e.touches[0].clientX; }, { passive: true });
    slider.addEventListener('touchend', function (e) {
      if (startX === null) return;
      var dx = e.changedTouches[0].clientX - startX;
      if (Math.abs(dx) > 50) show(index + (dx < 0 ? 1 : -1));
      startX = null;
    });
    show(0);
  });

  /* ======================================================================
     3. FORMULAIRE DE DON (4 étapes)
     ====================================================================== */
  (function () {
    var form = $('#don-form');
    if (!form) return;

    var LABELS = { 1: 'Montant', 2: 'Vos coordonnées', 3: 'Récapitulatif', 4: 'Merci' };
    var bars = $$('.progress i', form);
    var customWrap = $('.custom-amount', form);
    var customInput = $('#montant-libre');
    var state = { amount: 10000, custom: false, method: null, step: 1 };

    function goTo(step) {
      state.step = step;
      $$('.don-step', form).forEach(function (el) { el.hidden = Number(el.dataset.step) !== step; });
      bars.forEach(function (b, i) { b.classList.toggle('is-done', i < step); });
      $('[data-step-num]', form).textContent = step;
      $('[data-step-num-sr]', form).textContent = step;
      $('[data-step-label]', form).textContent = LABELS[step];
      $$('[data-error]', form).forEach(function (el) { el.textContent = ''; });
      if (step > 1) {
        var target = $('.don-step[data-step="' + step + '"] input, .don-step[data-step="' + step + '"] button', form);
        if (target) target.focus({ preventScroll: true });
        form.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }
    }
    function showError(step, msg) {
      var el = $('.don-step[data-step="' + step + '"] [data-error]', form);
      if (el) el.textContent = msg;
    }

    $$('.amount-btn', form).forEach(function (btn) {
      btn.addEventListener('click', function () {
        $$('.amount-btn', form).forEach(function (b) { b.setAttribute('aria-pressed', 'false'); });
        btn.setAttribute('aria-pressed', 'true');
        state.custom = btn.dataset.amount === 'autre';
        customWrap.classList.toggle('is-visible', state.custom);
        if (state.custom) customInput.focus(); else state.amount = Number(btn.dataset.amount);
        showError(1, '');
      });
    });

    function currentAmount() {
      if (!state.custom) return state.amount;
      var v = Math.round(Number(customInput.value));
      return isFinite(v) ? v : 0;
    }

    $$('.pay-btn', form).forEach(function (btn) {
      btn.addEventListener('click', function () {
        var amount = currentAmount();
        if (!amount || amount < CONFIG.minAmount) {
          customInput.setAttribute('aria-invalid', 'true');
          showError(1, 'Veuillez saisir un montant d’au moins ' + formatAmount(CONFIG.minAmount) + '.');
          if (state.custom) customInput.focus();
          return;
        }
        customInput.removeAttribute('aria-invalid');
        state.method = btn.dataset.method;
        $('[data-phone-hint]', form).hidden = state.method !== 'mobile-money';
        goTo(2);
      });
    });

    $('[data-next-step]', form).addEventListener('click', function () {
      var firstInvalid = null;
      ['prenom', 'nom', 'email'].forEach(function (n) {
        var f = form.elements[n];
        var ok = f.value.trim() !== '' && f.checkValidity();
        f.setAttribute('aria-invalid', String(!ok));
        if (!ok && !firstInvalid) firstInvalid = f;
      });
      var tel = form.elements.telephone;
      var telOk = state.method !== 'mobile-money' || /^\+?[0-9 ()-]{8,}$/.test(tel.value.trim());
      tel.setAttribute('aria-invalid', String(!telOk));
      if (!telOk && !firstInvalid) firstInvalid = tel;
      if (firstInvalid) {
        showError(2, 'Merci de compléter correctement les champs obligatoires.');
        firstInvalid.focus();
        return;
      }
      buildRecap();
      goTo(3);
    });

    function buildRecap() {
      var freq = form.elements.frequence.value === 'mensuel' ? 'Mensuel' : 'Ponctuel';
      var rows = [
        ['Type de don', freq],
        ['Montant', formatAmount(currentAmount()) + (freq === 'Mensuel' ? ' / mois' : '')],
        ['Paiement', state.method === 'carte' ? 'Carte bancaire' : 'Mobile Money'],
        ['Donateur', form.elements.prenom.value.trim() + ' ' + form.elements.nom.value.trim()],
        ['E-mail', form.elements.email.value.trim()]
      ];
      var dl = $('[data-recap]', form);
      dl.innerHTML = '';
      rows.forEach(function (r) {
        var div = document.createElement('div');
        var dt = document.createElement('dt'); dt.textContent = r[0];
        var dd = document.createElement('dd'); dd.textContent = r[1];
        div.appendChild(dt); div.appendChild(dd); dl.appendChild(div);
      });
    }

    $$('[data-back]', form).forEach(function (b) {
      b.addEventListener('click', function () { goTo(state.step - 1); });
    });

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (state.step !== 3) return;
      var don = {
        frequence: form.elements.frequence.value, montant: currentAmount(), devise: 'XOF',
        moyen_paiement: state.method, prenom: form.elements.prenom.value.trim(),
        nom: form.elements.nom.value.trim(), email: form.elements.email.value.trim(),
        telephone: form.elements.telephone.value.trim(), pays: form.elements.pays.value,
        newsletter: form.elements.newsletter.checked
      };
      var handler = CONFIG.processDonation;
      if (typeof handler !== 'function') {
        if (!CONFIG.demo) {
          showError(3, 'Le paiement en ligne sera bientôt disponible. En attendant, contactez-nous à savefuture24@gmail.com pour faire votre don.');
          return;
        }
        handler = function () { return new Promise(function (r) { setTimeout(r, 700); }); };
      }
      var submit = $('[data-submit]', form);
      submit.disabled = true;
      submit.textContent = 'Traitement…';
      Promise.resolve()
        .then(function () { return handler(don); })
        .then(function () {
          $('[data-thanks-msg]', form).textContent = 'Merci ' + don.prenom + ' ! Un reçu vous sera envoyé à ' + don.email + '.' +
            (CONFIG.demo && !CONFIG.processDonation ? ' (Démonstration : aucun paiement n’a été effectué.)' : '');
          goTo(4);
        })
        .catch(function () { showError(3, 'Une erreur est survenue lors du paiement. Veuillez réessayer.'); })
        .then(function () { submit.disabled = false; submit.textContent = 'Confirmer mon don'; });
    });
  })();

  /* ======================================================================
     4. FORMULAIRES GÉNÉRIQUES (contact, bénévolat, lettre d'information)
     ====================================================================== */
  $$('form[data-form]').forEach(function (form) {
    var error = $('[data-error]', form);
    var success = $('[data-success]', form);
    var submit = $('[type="submit"]', form);

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      error.textContent = '';
      var firstInvalid = null;
      $$('input, select, textarea', form).forEach(function (f) {
        if (f.type === 'hidden') return;
        var ok = f.checkValidity() && !(f.required && f.type !== 'checkbox' && !f.value.trim());
        if (f.required || f.value) f.setAttribute('aria-invalid', String(!ok));
        if (!ok && !firstInvalid) firstInvalid = f;
      });
      if (firstInvalid) {
        error.textContent = firstInvalid.type === 'email' && firstInvalid.value
          ? 'Veuillez saisir une adresse e-mail valide.'
          : firstInvalid.type === 'checkbox'
            ? 'Merci d’accepter l’utilisation de vos données pour continuer.'
            : 'Merci de compléter les champs obligatoires.';
        firstInvalid.focus();
        return;
      }

      var done = function () {
        $$('input, select, textarea, button', form).forEach(function (f) {
          if (f.type !== 'hidden') f.disabled = true;
        });
        success.classList.add('is-visible');
        if (CONFIG.demo && !CONFIG.formEndpoint) {
          success.textContent += ' (Démonstration : aucun message n’a réellement été envoyé.)';
        }
        success.focus && success.setAttribute('tabindex', '-1');
        success.focus();
      };

      if (!CONFIG.formEndpoint) {
        if (CONFIG.demo) { done(); return; }
        error.textContent = 'L’envoi en ligne n’est pas encore disponible. Écrivez-nous à savefuture24@gmail.com.';
        return;
      }
      submit.disabled = true;
      fetch(CONFIG.formEndpoint, {
        method: 'POST',
        headers: { Accept: 'application/json' },
        body: (function () { var d = new FormData(form); d.append('_formulaire', form.dataset.form); return d; })()
      })
        .then(function (r) { if (!r.ok) throw new Error(); done(); })
        .catch(function () {
          submit.disabled = false;
          error.textContent = 'L’envoi a échoué. Veuillez réessayer ou nous écrire à savefuture24@gmail.com.';
        });
    });
  });

  // Pré-sélection du sujet (contact.html?sujet=partenariat)
  var sujet = params.get('sujet');
  var sujetSelect = $('form[data-form="contact"] select[name="sujet"]');
  if (sujet && sujetSelect && $('option[value="' + CSS.escape(sujet) + '"]', sujetSelect)) sujetSelect.value = sujet;

  /* ======================================================================
     5. FILTRES
     ====================================================================== */
  $$('[data-filter-group]').forEach(function (group) {
    var name = group.dataset.filterGroup;
    var list = $('[data-filter-list="' + name + '"]');
    var empty = $('[data-filter-empty="' + name + '"]');
    if (!list) return;
    $$('[data-filter]', group).forEach(function (btn) {
      btn.addEventListener('click', function () {
        var f = btn.dataset.filter;
        $$('[data-filter]', group).forEach(function (b) { b.setAttribute('aria-pressed', String(b === btn)); });
        var visible = 0;
        $$('.card', list).forEach(function (c) {
          var show = f === 'all' || c.dataset.category === f;
          c.hidden = !show;
          if (show) visible++;
        });
        if (empty) empty.classList.toggle('is-visible', visible === 0);
      });
    });
  });

  /* ======================================================================
     6. GALERIE
     ====================================================================== */
  (function () {
    var gallery = $('[data-gallery]');
    var box = $('[data-lightbox]');
    if (!gallery || !box || typeof box.showModal !== 'function') return;
    var items = $$('[data-full]', gallery);
    var img = $('[data-lightbox-img]', box);
    var cap = $('[data-lightbox-caption]', box);
    var i = 0;
    function show(k) {
      i = (k + items.length) % items.length;
      var it = items[i];
      var thumb = $('img', it);
      img.src = it.dataset.full;
      img.alt = thumb.alt;
      var fc = it.parentElement.querySelector('figcaption');
      cap.textContent = (fc ? fc.textContent + ' — ' : '') + (i + 1) + ' / ' + items.length;
    }
    items.forEach(function (it, k) {
      it.addEventListener('click', function () { show(k); box.showModal(); });
    });
    $('[data-lightbox-prev]', box).addEventListener('click', function () { show(i - 1); });
    $('[data-lightbox-next]', box).addEventListener('click', function () { show(i + 1); });
    $('[data-lightbox-close]', box).addEventListener('click', function () { box.close(); });
    box.addEventListener('click', function (e) { if (e.target === box) box.close(); });
    box.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowLeft') show(i - 1);
      if (e.key === 'ArrowRight') show(i + 1);
    });
    box.addEventListener('close', function () { items[i].focus(); });
  })();

  /* ======================================================================
     7. PARTAGE : copier le lien
     ====================================================================== */
  $$('[data-copy-link]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var status = $('[data-copy-status]');
      var url = window.location.href.split('#')[0];
      var ok = function () { status.textContent = 'Lien copié dans le presse-papiers.'; };
      if (navigator.clipboard) navigator.clipboard.writeText(url).then(ok, function () { status.textContent = url; });
      else status.textContent = url;
    });
  });

  /* ======================================================================
     8. RECHERCHE (index généré par build.py : assets/js/search-index.js)
     ====================================================================== */
  (function () {
    var results = $('[data-search-results]');
    if (!results) return;
    var input = $('[data-search-input]');
    var status = $('[data-search-status]');
    var q = (params.get('q') || '').trim();
    input.value = q;
    if (!q) { status.textContent = 'Saisissez un ou plusieurs mots-clés.'; input.focus(); return; }

    var norm = function (s) { return s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); };
    var terms = norm(q).split(/\s+/).filter(function (t) { return t.length > 1; });
    var index = window.SF_SEARCH_INDEX || [];
    var hits = index.map(function (p) {
      var t = norm(p.t), d = norm(p.d), x = norm(p.x);
      var score = 0;
      var all = terms.every(function (term) {
        var s = 0;
        if (t.indexOf(term) > -1) s += 10;
        if (d.indexOf(term) > -1) s += 4;
        var m = x.split(term).length - 1;
        s += Math.min(m, 10);
        score += s;
        return s > 0;
      });
      return { p: p, score: all ? score : 0 };
    }).filter(function (h) { return h.score > 0; })
      .sort(function (a, b) { return b.score - a.score; });

    status.textContent = hits.length
      ? hits.length + ' résultat' + (hits.length > 1 ? 's' : '') + ' pour « ' + q + ' »'
      : 'Aucun résultat pour « ' + q + ' ». Essayez avec d’autres mots-clés.';

    function excerpt(p) {
      var x = p.x, nx = norm(x), pos = nx.indexOf(terms[0]);
      if (pos < 0) return p.d;
      var start = Math.max(0, pos - 80);
      return (start > 0 ? '… ' : '') + x.substr(start, 220) + ' …';
    }
    function highlight(el, text) {
      var nt = norm(text), i = 0, frag = document.createDocumentFragment();
      var re = new RegExp(terms.map(function (t) { return t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }).join('|'), 'g');
      var m;
      while ((m = re.exec(nt))) {
        frag.appendChild(document.createTextNode(text.slice(i, m.index)));
        var mark = document.createElement('mark'); mark.textContent = text.substr(m.index, m[0].length);
        frag.appendChild(mark); i = m.index + m[0].length;
      }
      frag.appendChild(document.createTextNode(text.slice(i)));
      el.appendChild(frag);
    }
    hits.slice(0, 20).forEach(function (h) {
      var li = document.createElement('li');
      var a = document.createElement('a'); a.href = h.p.u; a.textContent = h.p.t;
      var p = document.createElement('p'); highlight(p, excerpt(h.p));
      li.appendChild(a); li.appendChild(p); results.appendChild(li);
    });
  })();

  /* ======================================================================
     9. CONTENUS EXTERNES SOUMIS AU CONSENTEMENT + RÉSUMÉ DES CHOIX
     ====================================================================== */
  function refreshConsentUI() {
    var c = window.SFConsent ? window.SFConsent.get() : null;
    $$('[data-embed]').forEach(function (box) {
      var cat = box.dataset.consentCategory || 'external';
      if (c && c[cat] && !box.classList.contains('is-loaded')) {
        var f = document.createElement('iframe');
        f.src = box.dataset.src;
        f.title = 'Carte OpenStreetMap';
        f.loading = 'lazy';
        box.appendChild(f);
        box.classList.add('is-loaded');
      }
    });
    $$('[data-consent-summary]').forEach(function (el) {
      el.textContent = !c ? 'aucun choix enregistré'
        : 'mesure d’audience ' + (c.analytics ? 'acceptée' : 'refusée') +
          ', contenus externes ' + (c.external ? 'acceptés' : 'refusés') +
          ' (le ' + new Date(c.ts).toLocaleDateString('fr-FR') + ')';
    });
  }
  $$('[data-embed-accept]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var c = (window.SFConsent && window.SFConsent.get()) || {};
      window.SFConsent.set({ analytics: !!c.analytics, external: true });
    });
  });
  document.addEventListener('sf:consent', refreshConsentUI);
  refreshConsentUI();

  /* ======================================================================
     DYNAMISME : apparition au défilement, progression, retour en haut
     ====================================================================== */
  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // 1. Apparition progressive des blocs quand ils entrent à l'écran
  var revealSel = [
    'main .h2', 'main .big-title', 'main .rule', 'main .mission-lead', 'main .eyebrow',
    '.card', '.tile', '.value-card', '.step-card', '.team-card', '.impact__item',
    '.two-col > *', '.timeline li', '.gallery__fig', '.cta-band', '.split > *',
    '.don-cta__copy', '.don-cta__actions', '.chips li', '.faq details', '.prose > *',
    '.newsletter .container > *', '.terrain__intro', '.info-list li'
  ].join(',');
  var revealEls = Array.prototype.slice.call(document.querySelectorAll(revealSel)).filter(function (el) {
    return !el.closest('.hero, .page-hero, .site-header, .cookie-banner, .cookie-modal, [data-slider]');
  });
  if ('IntersectionObserver' in window && !reduceMotion) {
    revealEls.forEach(function (el) {
      el.classList.add('reveal');
      // Décalage en cascade entre éléments voisins (cartes d'une même grille)
      var sibs = el.parentElement ? Array.prototype.filter.call(el.parentElement.children, function (c) { return c.matches(revealSel); }) : [];
      var i = sibs.indexOf(el);
      if (i > 0) el.style.setProperty('--reveal-delay', Math.min(i, 4) * 0.05 + 's');
    });
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add('is-visible'); io.unobserve(e.target); }
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    revealEls.forEach(function (el) { io.observe(el); });
    window.addEventListener('beforeprint', function () {
      revealEls.forEach(function (el) { el.classList.add('is-visible'); });
    });
  }

  // 2. Barre de progression de lecture + bouton « retour en haut »
  var bar = document.createElement('div');
  bar.className = 'scroll-progress';
  bar.setAttribute('aria-hidden', 'true');
  document.body.appendChild(bar);

  var toTop = document.createElement('button');
  toTop.type = 'button';
  toTop.className = 'to-top';
  toTop.setAttribute('aria-label', 'Revenir en haut de la page');
  toTop.innerHTML = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 19V5M5 12l7-7 7 7"/></svg>';
  toTop.addEventListener('click', function () {
    window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
    var skip = document.querySelector('.skip-link');
    if (skip) skip.focus({ preventScroll: true });
  });
  document.body.appendChild(toTop);

  var ticking = false;
  var onScrollFx = function () {
    ticking = false;
    var max = document.documentElement.scrollHeight - window.innerHeight;
    var p = max > 0 ? Math.min(window.scrollY / max, 1) : 0;
    bar.style.transform = 'scaleX(' + p + ')';
    toTop.classList.toggle('is-shown', window.scrollY > window.innerHeight * 0.8);
  };
  window.addEventListener('scroll', function () {
    if (!ticking) { ticking = true; window.requestAnimationFrame(onScrollFx); }
  }, { passive: true });
  onScrollFx();
})();

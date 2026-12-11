/**
 * Grand Strand Digital — analytics consent + Microsoft Clarity loader.
 * Clarity project ID lives in CLARITY_PROJECT_ID below (single source of truth).
 * Script loads only after Accept. Choice is stored in localStorage.
 */
(function () {
  'use strict';

  var CLARITY_PROJECT_ID = 'zrfga6n0cj';
  var STORAGE_KEY = 'gsd-analytics-consent';
  var ACCEPTED = 'accepted';
  var DECLINED = 'declined';

  function readConsent() {
    try {
      return localStorage.getItem(STORAGE_KEY);
    } catch (e) {
      return null;
    }
  }

  function writeConsent(value) {
    try {
      localStorage.setItem(STORAGE_KEY, value);
    } catch (e) { /* private mode / blocked storage */ }
  }

  function clearConsent() {
    try {
      localStorage.removeItem(STORAGE_KEY);
    } catch (e) { /* ignore */ }
  }

  function prefersOptOut() {
    try {
      if (navigator.globalPrivacyControl === true) return true;
      var dnt = navigator.doNotTrack || window.doNotTrack || navigator.msDoNotTrack;
      if (dnt === '1' || dnt === 'yes') return true;
    } catch (e) { /* ignore */ }
    return false;
  }

  function ensureClarityStub() {
    window.clarity = window.clarity || function () {
      (window.clarity.q = window.clarity.q || []).push(arguments);
    };
  }

  function signalConsentGranted() {
    ensureClarityStub();
    // Consent API v2 only — the legacy boolean consent signal grants both
    // storages and would override ad_Storage: 'denied'.
    window.clarity('consentv2', {
      ad_Storage: 'denied',
      analytics_Storage: 'granted'
    });
  }

  function loadClarity() {
    if (document.getElementById('gsd-clarity-script')) return;
    ensureClarityStub();
    signalConsentGranted();
    var s = document.createElement('script');
    s.id = 'gsd-clarity-script';
    s.async = true;
    s.src = 'https://www.clarity.ms/tag/' + encodeURIComponent(CLARITY_PROJECT_ID);
    document.head.appendChild(s);
  }

  function removeBanner() {
    var el = document.getElementById('gsd-consent-banner');
    if (el && el.parentNode) el.parentNode.removeChild(el);
  }

  function injectStyles() {
    if (document.getElementById('gsd-consent-styles')) return;
    var css = document.createElement('style');
    css.id = 'gsd-consent-styles';
    // Banner uses fixed light text on the dark navy bar so contrast stays
    // strong in both light and dark page themes (no theme-token body color).
    css.textContent = [
      '#gsd-consent-banner{position:fixed;z-index:10000;left:0;right:0;bottom:0;',
      'padding:1rem clamp(1rem,4vw,1.5rem);',
      'padding-bottom:calc(1rem + env(safe-area-inset-bottom,0px));',
      'background:var(--bg-dark,#0a1f3c);color:#e8eef4;',
      'border-top:1px solid rgba(255,255,255,.13);',
      'box-shadow:0 -12px 40px -20px rgba(0,0,0,.55);',
      'font-family:var(--body,Lato,system-ui,sans-serif);',
      'animation:gsd-consent-in .35s cubic-bezier(.22,.61,.36,1)}',
      '@keyframes gsd-consent-in{from{transform:translateY(100%);opacity:0}',
      'to{transform:translateY(0);opacity:1}}',
      '#gsd-consent-banner .gsd-consent-inner{max-width:1140px;margin:0 auto;',
      'display:flex;flex-wrap:wrap;align-items:center;gap:1rem 1.25rem}',
      '#gsd-consent-banner .gsd-consent-copy{flex:1 1 18rem;min-width:0}',
      '#gsd-consent-banner .gsd-consent-title{margin:0 0 .35rem;',
      'font-family:var(--heading,Montserrat,system-ui,sans-serif);',
      'font-weight:700;font-size:.9rem;letter-spacing:.04em;text-transform:uppercase;color:#ffffff}',
      '#gsd-consent-banner .gsd-consent-text{margin:0;font-size:.875rem;line-height:1.55;',
      'color:#e8eef4}',
      '#gsd-consent-banner .gsd-consent-text a{color:#ffffff;text-decoration:underline;',
      'text-underline-offset:2px}',
      '#gsd-consent-banner .gsd-consent-text a:hover{color:var(--gold,#f5a623)}',
      '#gsd-consent-banner .gsd-consent-actions{display:flex;flex-wrap:wrap;gap:.65rem}',
      '#gsd-consent-banner .gsd-consent-btn{appearance:none;cursor:pointer;',
      'font-family:var(--heading,Montserrat,system-ui,sans-serif);',
      'font-weight:700;font-size:.75rem;letter-spacing:.12em;text-transform:uppercase;',
      'padding:.75rem 1.35rem;border:2px solid transparent;',
      'transition:transform .25s,background .2s,border-color .2s}',
      '#gsd-consent-banner .gsd-consent-btn:hover{transform:translateY(-1px)}',
      '#gsd-consent-banner .gsd-consent-btn:focus-visible{outline:3px solid var(--gold,#f5a623);',
      'outline-offset:3px}',
      '#gsd-consent-banner .gsd-consent-accept{background:var(--accent,#e8352c);',
      'color:#ffffff}',
      '#gsd-consent-banner .gsd-consent-accept:hover{background:var(--accent-hover,#c42a22)}',
      '#gsd-consent-banner .gsd-consent-decline{background:transparent;color:#ffffff;',
      'border-color:rgba(255,255,255,.35)}',
      '#gsd-consent-banner .gsd-consent-decline:hover{border-color:#ffffff}',
      '@media (prefers-reduced-motion:reduce){#gsd-consent-banner{animation:none}}'
    ].join('');
    document.head.appendChild(css);
  }

  function showBanner() {
    if (document.getElementById('gsd-consent-banner')) return;
    injectStyles();

    var banner = document.createElement('div');
    banner.id = 'gsd-consent-banner';
    banner.setAttribute('role', 'dialog');
    banner.setAttribute('aria-modal', 'false');
    banner.setAttribute('aria-labelledby', 'gsd-consent-title');
    banner.setAttribute('aria-describedby', 'gsd-consent-desc');

    banner.innerHTML =
      '<div class="gsd-consent-inner">' +
        '<div class="gsd-consent-copy">' +
          '<p class="gsd-consent-title" id="gsd-consent-title">Help us improve this site</p>' +
          '<p class="gsd-consent-text" id="gsd-consent-desc">' +
            'We use Microsoft Clarity for anonymous session analytics (heatmaps and replays). ' +
            'Form field values are masked. Accept to enable; Decline keeps Clarity off. ' +
            '<a href="privacy.html#analytics">Learn more</a>.' +
          '</p>' +
        '</div>' +
        '<div class="gsd-consent-actions">' +
          '<button type="button" class="gsd-consent-btn gsd-consent-decline" data-gsd-consent="decline">Decline</button>' +
          '<button type="button" class="gsd-consent-btn gsd-consent-accept" data-gsd-consent="accept">Accept</button>' +
        '</div>' +
      '</div>';

    document.body.appendChild(banner);

    banner.addEventListener('click', function (e) {
      var btn = e.target.closest('[data-gsd-consent]');
      if (!btn) return;
      var choice = btn.getAttribute('data-gsd-consent');
      if (choice === 'accept') {
        writeConsent(ACCEPTED);
        removeBanner();
        loadClarity();
      } else if (choice === 'decline') {
        writeConsent(DECLINED);
        removeBanner();
      }
    });

    var acceptBtn = banner.querySelector('.gsd-consent-accept');
    if (acceptBtn) acceptBtn.focus();
  }

  function resetConsentChoice() {
    clearConsent();
    removeBanner();
    var existing = document.getElementById('gsd-clarity-script');
    if (existing && existing.parentNode) existing.parentNode.removeChild(existing);
    if (prefersOptOut()) {
      writeConsent(DECLINED);
      return;
    }
    showBanner();
  }

  function bindResetControls() {
    document.addEventListener('click', function (e) {
      var btn = e.target.closest('[data-gsd-reset-consent]');
      if (!btn) return;
      e.preventDefault();
      resetConsentChoice();
      var status = document.getElementById('gsd-consent-reset-status');
      if (status) {
        status.textContent = 'Your analytics cookie choice was cleared. Choose Accept or Decline in the banner below.';
      }
      var banner = document.getElementById('gsd-consent-banner');
      if (banner) {
        try { banner.scrollIntoView({ behavior: 'smooth', block: 'end' }); } catch (err) { /* ignore */ }
      }
    });
  }

  function init() {
    bindResetControls();

    var stored = readConsent();

    // Global Privacy Control / Do Not Track: never load Clarity while active.
    if (prefersOptOut()) {
      if (stored !== ACCEPTED) writeConsent(DECLINED);
      return;
    }

    if (stored === ACCEPTED) {
      loadClarity();
      return;
    }
    if (stored === DECLINED) return;

    showBanner();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();

/**
 * Lukexx Technology — Lightweight Progressive Enhancement JS
 * Handles: theme switching, mobile navigation drawer, accordions, password toggle,
 * and client-side form submission loading states (prevents double-submit).
 */
(function () {
  'use strict';

  // ---- Theme management (light default, optional dark) ----
  const THEME_KEY = 'lukexx_theme';

  function applyTheme(theme) {
    const isDark = theme === 'dark';
    document.documentElement.classList.toggle('dark', isDark);
    document.querySelectorAll('[data-theme-toggle]').forEach((btn) => {
      btn.setAttribute('aria-pressed', String(isDark));
      btn.setAttribute('aria-label', isDark ? 'Switch to light theme' : 'Switch to dark theme');
      const sun = btn.querySelector('[data-icon-sun]');
      const moon = btn.querySelector('[data-icon-moon]');
      if (sun && moon) {
        sun.classList.toggle('hidden', !isDark);
        moon.classList.toggle('hidden', isDark);
      }
    });
  }

  // Initialize official Lucide Icons with uniform stroke weight
  function initIcons() {
    if (window.lucide && typeof window.lucide.createIcons === 'function') {
      window.lucide.createIcons({ attrs: { 'stroke-width': 1.75 } });
    }
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initIcons);
  } else {
    initIcons();
  }

  // Auto-dismiss alerts strictly within configured duration (max 5 seconds total)
  function initAlerts() {
    document.querySelectorAll('[data-auto-dismiss]').forEach((el) => {
      const totalMs = Math.min(parseInt(el.getAttribute('data-auto-dismiss'), 10) || 5000, 5000);
      const fadeMs = 300;
      setTimeout(() => {
        el.classList.add('opacity-0');
        setTimeout(() => el.remove(), fadeMs);
      }, Math.max(0, totalMs - fadeMs));
    });
  }

  // Live countdown timer for 6-digit verification code expiry
  function initCountdowns() {
    document.querySelectorAll('[data-countdown-expires]').forEach((el) => {
      const targetMs = parseInt(el.getAttribute('data-countdown-expires'), 10);
      if (!targetMs) return;

      function tick() {
        const remainingSec = Math.max(0, Math.floor((targetMs - Date.now()) / 1000));
        if (remainingSec <= 0) {
          el.textContent = 'Expired';
          el.classList.add('text-[#B91C1C]', 'dark:text-red-400');
          return false;
        }
        const mins = Math.floor(remainingSec / 60);
        const secs = remainingSec % 60;
        el.textContent = `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
        return true;
      }

      if (tick()) {
        const timer = setInterval(() => {
          if (!tick()) clearInterval(timer);
        }, 1000);
      }
    });
  }

  // Initialize from saved preference (default: light)
  const savedTheme = localStorage.getItem(THEME_KEY) || 'light';
  applyTheme(savedTheme);
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
      initAlerts();
      initCountdowns();
    });
  } else {
    initAlerts();
    initCountdowns();
  }

  document.addEventListener('click', function (e) {
    const themeBtn = e.target.closest('[data-theme-toggle]');
    if (themeBtn) {
      const next = document.documentElement.classList.contains('dark') ? 'light' : 'dark';
      localStorage.setItem(THEME_KEY, next);
      applyTheme(next);
      return;
    }

    // ---- Mobile Navigation Drawer ----
    const openNavBtn = e.target.closest('[data-nav-open]');
    if (openNavBtn) {
      const drawer = document.getElementById('mobile-nav-drawer');
      if (drawer) {
        drawer.classList.remove('hidden');
        document.body.classList.add('overflow-hidden');
        openNavBtn.setAttribute('aria-expanded', 'true');
      }
      return;
    }

    const closeNavBtn = e.target.closest('[data-nav-close]');
    if (closeNavBtn) {
      const drawer = document.getElementById('mobile-nav-drawer');
      const openBtn = document.querySelector('[data-nav-open]');
      if (drawer) {
        drawer.classList.add('hidden');
        document.body.classList.remove('overflow-hidden');
        if (openBtn) openBtn.setAttribute('aria-expanded', 'false');
      }
      return;
    }

    // ---- Accessible Accordion ----
    const accTrigger = e.target.closest('[data-accordion-trigger]');
    if (accTrigger) {
      const panelId = accTrigger.getAttribute('aria-controls');
      const panel = panelId ? document.getElementById(panelId) : null;
      if (panel) {
        const expanded = accTrigger.getAttribute('aria-expanded') === 'true';
        accTrigger.setAttribute('aria-expanded', String(!expanded));
        panel.classList.toggle('hidden', expanded);
        const icon = accTrigger.querySelector('[data-accordion-icon]');
        if (icon) icon.classList.toggle('rotate-180', !expanded);
      }
      return;
    }

    // ---- Toggle collapsible panel/form (dashboard action buttons) ----
    const panelBtn = e.target.closest('[data-toggle-panel]');
    if (panelBtn) {
      const targetId = panelBtn.getAttribute('data-toggle-panel');
      const target = targetId ? document.getElementById(targetId) : null;
      if (target) {
        target.classList.toggle('hidden');
        if (!target.classList.contains('hidden')) {
          const firstInput = target.querySelector('input, select, textarea');
          if (firstInput) firstInput.focus();
        }
      }
      return;
    }

    // ---- Dismiss alert manually ----
    const closeAlertBtn = e.target.closest('[data-alert-close]');
    if (closeAlertBtn) {
      const alertBox = closeAlertBtn.closest('[data-auto-dismiss]');
      if (alertBox) alertBox.remove();
      return;
    }

    // ---- Password visibility toggle ----
    const pwToggle = e.target.closest('[data-password-toggle]');
    if (pwToggle) {
      const inputId = pwToggle.getAttribute('data-password-toggle');
      const input = inputId ? document.getElementById(inputId) : null;
      if (input) {
        const showing = input.type === 'text';
        input.type = showing ? 'password' : 'text';
        pwToggle.setAttribute('aria-label', showing ? 'Show password' : 'Hide password');
        pwToggle.setAttribute('aria-pressed', String(!showing));
      }
    }
  });

  // Escape key closes mobile drawer
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      const drawer = document.getElementById('mobile-nav-drawer');
      if (drawer && !drawer.classList.contains('hidden')) {
        drawer.classList.add('hidden');
        document.body.classList.remove('overflow-hidden');
        const openBtn = document.querySelector('[data-nav-open]');
        if (openBtn) openBtn.setAttribute('aria-expanded', 'false');
      }
    }
  });

  // Prevent accidental double submission on POST forms
  document.addEventListener('submit', function (e) {
    const form = e.target;
    if (form.dataset.noLoading === 'true') return;
    const submitBtn = form.querySelector('button[type="submit"]');
    if (submitBtn && !submitBtn.disabled) {
      submitBtn.disabled = true;
      const loadingText = submitBtn.dataset.loadingText;
      if (loadingText) {
        submitBtn.dataset.originalText = submitBtn.textContent.trim();
        submitBtn.textContent = loadingText;
      }
    }
  });
})();

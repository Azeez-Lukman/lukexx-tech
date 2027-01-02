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

  // Upgrade every native <select class="form-input"> into a sleek Lukexx dropdown
  function initCustomSelects() {
    const selects = document.querySelectorAll('select.form-input:not([data-lkx-enhanced])');
    selects.forEach((native) => {
      native.dataset.lkxEnhanced = 'true';
      native.classList.add('sr-only');
      native.setAttribute('tabindex', '-1');

      const wrapper = document.createElement('div');
      wrapper.className = 'relative w-full';
      native.parentNode.insertBefore(wrapper, native);
      wrapper.appendChild(native);

      const trigger = document.createElement('button');
      trigger.type = 'button';
      trigger.className = 'lkx-select-trigger';
      trigger.setAttribute('aria-haspopup', 'listbox');
      trigger.setAttribute('aria-expanded', 'false');

      const labelSpan = document.createElement('span');
      labelSpan.className = 'truncate';
      const chevron = document.createElement('span');
      chevron.className = 'shrink-0 text-[#5B606B] transition-transform duration-150 dark:text-[#9CA0A8]';
      chevron.innerHTML = '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>';

      trigger.appendChild(labelSpan);
      trigger.appendChild(chevron);
      wrapper.appendChild(trigger);

      const menu = document.createElement('div');
      menu.className = 'lkx-select-menu hidden';
      menu.setAttribute('role', 'listbox');

      const allOptions = Array.from(native.options);
      let searchInput = null;
      if (allOptions.length >= 10) {
        const searchWrap = document.createElement('div');
        searchWrap.className = 'border-b border-[#E8E8E8] p-2 dark:border-[#232730]';
        searchInput = document.createElement('input');
        searchInput.type = 'text';
        searchInput.placeholder = 'Filter options...';
        searchInput.className = 'w-full rounded-lg border border-[#E8E8E8] bg-[#F7F7F8] px-3 py-1.5 text-xs text-[#17191E] placeholder-[#7C828D] focus:border-[#C6A15B] focus:outline-none dark:border-[#262932] dark:bg-[#0B0D11] dark:text-[#F4F5F7]';
        searchWrap.appendChild(searchInput);
        menu.appendChild(searchWrap);
      }

      const listContainer = document.createElement('div');
      listContainer.className = 'max-h-64 overflow-y-auto py-1';
      menu.appendChild(listContainer);
      wrapper.appendChild(menu);

      function updateLabel() {
        const selected = native.options[native.selectedIndex];
        labelSpan.textContent = selected ? selected.text : '';
        if (!selected || selected.value === '') {
          labelSpan.classList.add('text-[#7C828D]');
        } else {
          labelSpan.classList.remove('text-[#7C828D]');
        }
      }

      function renderOptions(filter = '') {
        listContainer.innerHTML = '';
        const q = filter.trim().toLowerCase();
        let anyVisible = false;

        Array.from(native.children).forEach((child) => {
          if (child.tagName === 'OPTGROUP') {
            const matching = Array.from(child.children).filter(
              (opt) => !q || opt.text.toLowerCase().includes(q)
            );
            if (matching.length === 0) return;
            const header = document.createElement('div');
            header.className = 'lkx-select-group';
            header.textContent = child.label;
            listContainer.appendChild(header);
            matching.forEach((opt) => {
              listContainer.appendChild(makeOptionBtn(opt));
              anyVisible = true;
            });
          } else if (child.tagName === 'OPTION') {
            if (q && !child.text.toLowerCase().includes(q)) return;
            listContainer.appendChild(makeOptionBtn(child));
            anyVisible = true;
          }
        });

        if (!anyVisible) {
          const empty = document.createElement('div');
          empty.className = 'px-3.5 py-4 text-center text-xs text-[#5B606B] dark:text-[#9CA0A8]';
          empty.textContent = 'No matching options';
          listContainer.appendChild(empty);
        }
      }

      function makeOptionBtn(opt) {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'lkx-select-option';
        btn.setAttribute('role', 'option');
        const isSelected = opt.value === native.value;
        btn.setAttribute('data-selected', String(isSelected));
        btn.innerHTML = `<span>${opt.text}</span>` + (isSelected
          ? '<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>'
          : '');
        btn.addEventListener('click', () => {
          native.value = opt.value;
          native.dispatchEvent(new Event('change', { bubbles: true }));
          updateLabel();
          closeMenu();
        });
        return btn;
      }

      function openMenu() {
        document.querySelectorAll('.lkx-select-menu').forEach((m) => {
          if (m !== menu) m.classList.add('hidden');
        });
        renderOptions(searchInput ? searchInput.value : '');
        menu.classList.remove('hidden');
        trigger.setAttribute('aria-expanded', 'true');
        chevron.classList.add('rotate-180');
        if (searchInput) {
          searchInput.value = '';
          setTimeout(() => searchInput.focus(), 10);
        }
      }

      function closeMenu() {
        menu.classList.add('hidden');
        trigger.setAttribute('aria-expanded', 'false');
        chevron.classList.remove('rotate-180');
      }

      trigger.addEventListener('click', (e) => {
        e.stopPropagation();
        if (menu.classList.contains('hidden')) openMenu();
        else closeMenu();
      });

      if (searchInput) {
        searchInput.addEventListener('input', () => renderOptions(searchInput.value));
        searchInput.addEventListener('click', (e) => e.stopPropagation());
      }

      document.addEventListener('click', (e) => {
        if (!wrapper.contains(e.target)) closeMenu();
      });
      document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') closeMenu();
      });

      updateLabel();
    });
  }

  // Initialize from saved preference (default: light)
  const savedTheme = localStorage.getItem(THEME_KEY) || 'light';
  applyTheme(savedTheme);
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
      initAlerts();
      initCountdowns();
      initCustomSelects();
    });
  } else {
    initAlerts();
    initCountdowns();
    initCustomSelects();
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

  // Prevent accidental double submission on POST forms (skip if validation called preventDefault)
  document.addEventListener('submit', function (e) {
    const form = e.target;
    if (form.dataset.noLoading === 'true') return;
    if (e.defaultPrevented) return;
    const submitBtn = form.querySelector('button[type="submit"]');
    if (submitBtn && !submitBtn.disabled) {
      // Wait one tick so inline form submit validators on child elements finish first
      setTimeout(function () {
        if (e.defaultPrevented) return;
        submitBtn.disabled = true;
        const loadingText = submitBtn.dataset.loadingText;
        if (loadingText) {
          submitBtn.dataset.originalHtml = submitBtn.innerHTML;
          submitBtn.textContent = loadingText;
        }
      }, 0);
    }
  });

  // ---- Subtle on-scroll effects (gold progress bar + fade-up reveal) ----
  function initScrollEffects() {
    const progressBar = document.getElementById('lkx-scroll-progress');
    if (progressBar) {
      let ticking = false;
      const updateProgress = () => {
        const doc = document.documentElement;
        const max = doc.scrollHeight - doc.clientHeight;
        const pct = max > 0 ? Math.min(100, (window.scrollY / max) * 100) : 0;
        progressBar.style.width = pct.toFixed(2) + '%';
        ticking = false;
      };
      window.addEventListener('scroll', () => {
        if (!ticking) {
          window.requestAnimationFrame(updateProgress);
          ticking = true;
        }
      }, { passive: true });
      updateProgress();
    }

    const prefersReduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (prefersReduced || !('IntersectionObserver' in window)) return;

    // Animate sections and staggered cards on public pages
    if (!progressBar) return;
    const sections = Array.from(document.querySelectorAll('#main-content > section:not(:first-child), [data-reveal]'));
    const cards = Array.from(document.querySelectorAll('#main-content > section:not(:first-child) article, #main-content > section:not(:first-child) .grid > a'));
    const targets = Array.from(new Set([...sections, ...cards]));
    if (!targets.length) return;

    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -80px 0px' });

    targets.forEach((el) => {
      const rect = el.getBoundingClientRect();
      if (rect.top < window.innerHeight * 0.92) return;
      el.classList.add('lkx-reveal');
      // Add gentle stagger delay for sibling cards inside grids
      if (el.parentElement && el.parentElement.classList.contains('grid')) {
        const idx = Array.from(el.parentElement.children).indexOf(el);
        if (idx > 0 && idx < 6) {
          el.style.transitionDelay = `${idx * 120}ms`;
        }
      }
      observer.observe(el);
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initScrollEffects);
  } else {
    initScrollEffects();
  }
})();

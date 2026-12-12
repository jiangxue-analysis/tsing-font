/* Tsing: persistent instruments, hash-addressable chapters, progressive motion. */
(() => {
  'use strict';

  function initialize() {
    const root = document.documentElement;
    const deck = document.querySelector('.screen-deck');
    const screens = [...document.querySelectorAll('section[data-screen]')];
    const byScreen = new Map(screens.map((section) => [section.id, section]));
    const home = byScreen.get('top');
    const toggle = document.getElementById('motion-toggle');
    const replayControls = [...new Set([document.getElementById('replay-intro'), ...document.querySelectorAll('[data-replay]')])].filter(Boolean);
    const replayIntro = document.getElementById('replay-intro') || replayControls[0];
    const replayMotion = document.getElementById('replay-motion');
    const boot = document.querySelector('.boot-screen');
    const bootValue = document.getElementById('boot-value');
    const bootBar = document.getElementById('boot-bar');
    const skipIntro = document.getElementById('skip-intro');
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
    const gsap = window.gsap;
    const preferenceKey = 'tsing-motion';
    const navigation = [...document.querySelectorAll('.rail-nav a[href]')];
    const bootPending = root.dataset.boot === 'pending';
    const navigationType = performance.getEntriesByType?.('navigation')[0]?.type;
    let available = Boolean(gsap);
    let userPaused = false;
    let enabled = false;
    let current;
    let pending;
    let chapterContext;
    let chapterTimeline;
    let shellContext;
    let shellTimeline;
    let introContext;
    let introTimeline;
    let introGeneration = 0;
    let introActive = false;
    let fontTimer;
    let focusReturn;
    let routingFocus = false;
    let homeStarted = false;
    let initializing = true;
    let lastURL = location.href;

    try { userPaused = localStorage.getItem(preferenceKey) === 'off'; } catch (_) { /* Storage is optional. */ }

    function dial(type, reason) {
      if (type === 'start' && current !== home) return;
      if (type === 'start') homeStarted = true;
      if (type === 'finish' && current === home) homeStarted = true;
      document.dispatchEvent(new CustomEvent(`tsing:dial-${type}`, { detail: { reason, screen: current?.id || 'top' } }));
    }
    function hideBoot() {
      window.clearTimeout(window.__tsingBootWatchdog);
      root.dataset.boot = 'done';
      if (boot) { boot.hidden = true; boot.setAttribute('aria-hidden', 'true'); }
    }
    function getTarget(hash = location.hash) {
      let id;
      try { id = decodeURIComponent(hash.replace(/^#/, '')); } catch (_) { id = ''; }
      const element = document.getElementById(id);
      const section = byScreen.get(id) || element?.closest('section[data-screen]');
      if (section && byScreen.has(section.id)) return { section, element: element || section };
      if (id === 'main') return { section: current || home || screens[0], element: current || home || screens[0] };
      return { section: home || screens[0], element: home || screens[0] };
    }
    function headingFor(section) {
      return section?.querySelector('.screen-heading h1, .screen-heading h2, .hero-word, h1, h2') || section?.querySelector('.screen-heading') || section;
    }
    function focusHeading(section) {
      const heading = headingFor(section);
      if (!heading) return;
      if (!heading.hasAttribute('tabindex')) heading.setAttribute('tabindex', '-1');
      routingFocus = true;
      heading.focus({ preventScroll: true });
      routingFocus = false;
    }
    function scrollToScreen(section, element, mode) {
      if (!mode) return;
      section.querySelector('.chapter-scroll')?.scrollTo({ top: 0, behavior: 'instant' });
      const target = element?.isConnected ? element : section;
      if (target === section && matchMedia('(min-width: 861px)').matches) {
        window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
        return;
      }
      if (mode === 'hash') {
        requestAnimationFrame(() => {
          if (current !== section) return;
          const box = target.getBoundingClientRect();
          // The browser may already have performed its own hash scrolling.
          if (box.top < 0 || box.top > innerHeight * 0.8) target.scrollIntoView({ behavior: 'instant', block: 'start' });
        });
      } else target.scrollIntoView({ behavior: 'instant', block: 'start' });
    }
    function activate(section, options = {}) {
      if (!section) return;
      const previous = current;
      current = section;
      for (const item of screens) {
        const active = item === section;
        item.toggleAttribute('data-active', active);
        item.inert = !active;
        if (active) item.removeAttribute('aria-hidden');
        else item.setAttribute('aria-hidden', 'true');
      }
      root.dataset.screen = section.id;
      for (const link of navigation) {
        const target = getTarget(link.hash);
        if (target.section === section) link.setAttribute('aria-current', 'page');
        else link.removeAttribute('aria-current');
      }
      if (previous !== section) {
        homeStarted = false;
        if (previous === home) dial('finish', 'chapter-left');
        document.dispatchEvent(new CustomEvent('tsing:screenchange', { detail: { id: section.id, previous: previous?.id || null } }));
      }
      if (options.focus) focusHeading(section);
      scrollToScreen(section, options.element, options.scroll);
    }
    function cancelChapter(commitPending = false) {
      if (chapterContext) chapterContext.revert();
      chapterContext = null;
      chapterTimeline = null;
      const waiting = pending;
      pending = null;
      if (deck) deck.removeAttribute('aria-busy');
      if (commitPending && waiting) activate(waiting.section, waiting.options);
    }
    function setReplayState(playing) {
      for (const control of replayControls) {
        control.dataset.playing = String(playing);
        const label = control.querySelector('[data-replay-label]');
        if (label) label.textContent = playing ? 'SKIP INTRO' : 'REPLAY INTRO';
        else if (control === replayIntro) control.textContent = playing ? 'SKIP INTRO ×' : 'REPLAY INTRO ↻';
        control.setAttribute('aria-label', playing ? 'Skip the current intro' : 'Replay the current chapter intro');
      }
    }
    function cancelShell() {
      if (shellContext) shellContext.revert();
      shellContext = null;
      shellTimeline = null;
      setReplayState(false);
    }
    function finishIntro(reveal = true) {
      introActive = false;
      introGeneration += 1;
      window.clearTimeout(fontTimer);
      const skipHadFocus = boot?.contains(document.activeElement);
      if (introContext) introContext.revert();
      introContext = null;
      introTimeline = null;
      hideBoot();
      if (reveal) {
        cancelChapter(true);
        cancelShell();
        dial('finish', 'intro-skipped');
      }
      if (skipHadFocus) {
        if (focusReturn?.isConnected && !focusReturn.disabled) focusReturn.focus({ preventScroll: true });
        else focusHeading(current);
      }
      focusReturn = null;
    }
    // Exclude the dial and all of its ancestors: it owns its drawing animation.
    function partsFor(section) {
      if (!section) return { headings: [], body: [], rules: [] };
      const safe = (element) => !element.matches('.hero-art, canvas') && !element.querySelector('.hero-art');
      const headings = [...section.querySelectorAll('.screen-heading')].filter(safe);
      const bodies = [...section.querySelectorAll('.screen-body')];
      let body = bodies.flatMap((element) => [...element.children]).filter(safe);
      if (!body.length) body = [...section.querySelectorAll('.hero-details > :not(.hero-word), .hero-coordinate, .home-caption, .home-actions, .hero-actions, .hud-part, .center-top, .center-base, .dial-callout.callout-upper, .dial-cross')].filter(safe);
      body = body.filter((element) => !headings.some((heading) => heading === element || heading.contains(element)));
      body = body.filter((element) => !body.some((other) => other !== element && other.contains(element))).slice(0, 12);
      const rules = [...section.querySelectorAll('.screen-rule, .screen-line, .datum-rule')].filter(safe);
      return { headings, body, rules };
    }
    function addEntrance(timeline, section, at = 0, keepHeading = false) {
      const parts = partsFor(section);
      const isHome = section === home;
      const modules = isHome ? parts.body.filter(element => element.closest('.right-console')) : [];
      const center = isHome ? parts.body.filter(element => element.matches('.center-top, .center-base')) : [];
      const body = parts.body.filter(element => !modules.includes(element) && !center.includes(element));
      if (parts.headings.length && !keepHeading) timeline.fromTo(parts.headings, {
        x: 10, opacity: 0.4, clipPath: 'inset(0 100% 0 0)'
      }, { x: 0, opacity: 1, clipPath: 'inset(0 0% 0 0)', duration: 0.42, immediateRender: true, clearProps: 'transform,opacity,clipPath' }, at);
      if (parts.rules.length) timeline.fromTo(parts.rules, { clipPath: 'inset(0 100% 0 0)' }, {
        clipPath: 'inset(0 0% 0 0)', duration: 0.55, stagger: 0.04, immediateRender: true, clearProps: 'clipPath'
      }, at + 0.05);
      if (body.length) timeline.fromTo(body, {
        y: 6, opacity: 0.25, clipPath: 'inset(0 100% 0 0)'
      }, { y: 0, opacity: 1, clipPath: 'inset(0 0% 0 0)', duration: 0.44, stagger: 0.045, immediateRender: true, clearProps: 'transform,opacity,clipPath' }, at + (isHome ? 0.28 : 0.12));
      if (center.length) timeline.fromTo(center, { opacity: 0, clipPath: 'inset(0 100% 0 0)' }, {
        opacity: 1, clipPath: 'inset(0 0% 0 0)', duration: 0.6, stagger: 0.3, immediateRender: true, clearProps: 'opacity,clipPath'
      }, at + 0.5);
      if (modules.length) timeline.fromTo(modules, { opacity: 0, clipPath: 'inset(0 100% 0 0)' }, {
        opacity: 1, clipPath: 'inset(0 0% 0 0)', duration: 0.62, stagger: 0.14, immediateRender: true, clearProps: 'opacity,clipPath'
      }, at + 0.65);
      // The atlas owns its sector, marker and scan transitions.
      if (isHome) timeline.call(() => dial('start', 'home-appearing'), [], at + 0.38);
    }
    function assembleShell() {
      cancelShell();
      if (!enabled) return;
      shellContext = gsap.context(() => {});
      shellContext.add(() => {
        setReplayState(true);
        shellTimeline = gsap.timeline({ defaults: { ease: 'power2.out', immediateRender: false }, onComplete: () => setReplayState(false) });
        const edges = document.querySelectorAll('.machine-edge');
        // Preserve the CSS transform on any mirrored right-hand frame.
        if (edges.length) shellTimeline.fromTo(edges, {
          opacity: 0.3, clipPath: index => index % 2 ? 'inset(100% 0 0 0)' : 'inset(0 0 100% 0)'
        }, { opacity: 1, clipPath: 'inset(0 0 0 0)', duration: 1.05, ease: 'power1.inOut', immediateRender: true, clearProps: 'opacity,clipPath' }, 0);
        const labels = document.querySelectorAll('.site-rail .rail-about, .site-rail .rail-label, .site-rail .instrument-label');
        if (labels.length) shellTimeline.fromTo(labels, { opacity: 0, clipPath: 'inset(0 100% 0 0)' }, {
          opacity: 1, clipPath: 'inset(0 0 0 0)', duration: 0.45, stagger: 0.1, immediateRender: true, clearProps: 'opacity,clipPath'
        }, 0.2);
        const modules = [...document.querySelectorAll('.site-rail .hud-part')].filter(element =>
          !element.contains(document.activeElement) && !element.querySelector('.rail-nav') &&
          !element.parentElement?.closest('.site-rail .hud-part'));
        if (modules.length) shellTimeline.fromTo(modules, { opacity: 0, clipPath: 'inset(0 100% 0 0)' }, {
          opacity: 1, clipPath: 'inset(0 0 0 0)', duration: 0.6, stagger: 0.15, immediateRender: true, clearProps: 'opacity,clipPath'
        }, 0.4);
        const meters = document.querySelectorAll('.site-rail .case-rule, .site-rail .level-meter, .site-rail .datum-rule');
        if (meters.length) shellTimeline.fromTo(meters, { clipPath: 'inset(0 100% 0 0)' }, {
          clipPath: 'inset(0 0 0 0)', duration: 0.8, stagger: 0.12, immediateRender: true, clearProps: 'clipPath'
        }, 0.65);
        if (navigation.length) shellTimeline.fromTo(navigation, { opacity: 0.2, clipPath: 'inset(0 100% 0 0)' }, {
          opacity: 1, clipPath: 'inset(0 0 0 0)', duration: 0.4, stagger: 0.11, immediateRender: true, clearProps: 'opacity,clipPath'
        }, 0.8);
        const lights = document.querySelectorAll('.rail-nav a i, .rail-nav .nav-marker');
        if (lights.length) shellTimeline.fromTo(lights, { opacity: 0 }, {
          opacity: 1, duration: 0.22, stagger: 0.11, immediateRender: true, clearProps: 'opacity'
        }, 1.1);
        // Keep the visible skip control through the atlas reveal.
        if (current === home) shellTimeline.to({}, { duration: 0.01 }, 2.1);
      });
    }
    function enterCurrent(keepHeading = false) {
      cancelChapter();
      if (!enabled || !current) { dial('finish', 'static-chapter'); return; }
      chapterContext = gsap.context(() => {});
      chapterContext.add(() => {
        chapterTimeline = gsap.timeline({ defaults: { ease: 'power2.out', immediateRender: false } });
        addEntrance(chapterTimeline, current, 0, keepHeading);
      });
    }
    function switchScreen(section, options = {}) {
      if (!section) return;
      if (introActive) finishIntro();
      cancelChapter();
      // A user's navigation always takes precedence over decorative assembly.
      cancelShell();
      if (section === current) {
        if (options.focus) focusHeading(section);
        scrollToScreen(section, options.element, options.scroll);
        return;
      }
      const shouldAnimate = enabled && !document.hidden && options.animate !== false;
      if (!shouldAnimate) {
        activate(section, options);
        dial('finish', 'static-navigation');
        return;
      }
      const outgoing = partsFor(current);
      pending = { section, options };
      if (deck) deck.setAttribute('aria-busy', 'true');
      try {
        chapterContext = gsap.context(() => {});
        chapterContext.add(() => {
          chapterTimeline = gsap.timeline({ defaults: { ease: 'power2.inOut', immediateRender: false }, onComplete: () => {
            if (deck) deck.removeAttribute('aria-busy');
          } });
          const pieces = [...outgoing.headings, ...outgoing.body].slice(0, 7);
          if (pieces.length) chapterTimeline.to(pieces, {
            x: (index) => index % 2 ? 22 : -22, opacity: 0,
            clipPath: (index) => index % 2 ? 'inset(0 0 0 100%)' : 'inset(0 100% 0 0)',
            duration: 0.15, stagger: 0.018
          }, 0);
          const swapAt = pieces.length ? 0.26 : 0;
          chapterTimeline.call(() => { pending = null; activate(section, options); }, [], swapAt);
          addEntrance(chapterTimeline, section, swapAt, options.focus);
        });
      } catch (error) {
        cancelChapter(true);
        activate(section, options);
        available = false;
        setMotion(false);
        console.warn('Tsing chapter motion is unavailable; showing the static chapter.', error);
      }
    }
    function startIntro(manual = false) {
      finishIntro(false);
      cancelChapter(true);
      cancelShell();
      if (!enabled || !boot || document.hidden) {
        hideBoot();
        if (current === home) dial('finish', 'intro-unavailable');
        return;
      }
      introActive = true;
      focusReturn = manual ? replayIntro : null;
      const generation = ++introGeneration;
      root.dataset.boot = 'running';
      boot.hidden = false;
      boot.setAttribute('aria-hidden', 'false');
      const progress = { value: 0 };
      let fontSettled = false;
      let reachedFontStage = false;
      let opening = false;
      function updateProgress() {
        const value = Math.round(progress.value);
        if (bootValue) bootValue.textContent = String(value).padStart(3, '0');
        if (bootBar) {
          bootBar.style.transform = `scaleX(${value / 100})`;
          bootBar.closest('[role="progressbar"]')?.setAttribute('aria-valuenow', String(value));
        }
      }
      introContext = gsap.context(() => {});
      introContext.add((self) => {
        const content = boot.querySelector('.boot-content');
        const left = boot.querySelector('.boot-curtain.left');
        const right = boot.querySelector('.boot-curtain.right');
        gsap.set(boot.querySelectorAll('.boot-curtain'), { xPercent: 0 });
        if (content) gsap.set(content, { opacity: 1, y: 0 });
        updateProgress();
        self.add('open', () => {
          if (!introActive || generation !== introGeneration || opening || !fontSettled || !reachedFontStage) return;
          opening = true;
          introTimeline = gsap.timeline({ defaults: { ease: 'power2.out' }, onComplete: () => {
            const skipHadFocus = boot.contains(document.activeElement);
            introActive = false;
            hideBoot();
            if (skipHadFocus) {
              if (focusReturn?.isConnected) focusReturn.focus({ preventScroll: true });
              else focusHeading(current);
            }
            focusReturn = null;
          } });
          introTimeline.to(progress, { value: 100, duration: 0.2, onUpdate: updateProgress }, 0);
          if (content) introTimeline.to(content, { opacity: 0, y: -8, duration: 0.18 }, 0.23);
          if (left) introTimeline.to(left, { xPercent: -101, duration: 0.64, ease: 'power3.inOut' }, 0.3);
          if (right) introTimeline.to(right, { xPercent: 101, duration: 0.64, ease: 'power3.inOut' }, 0.3);
          introTimeline.call(() => { enterCurrent(); assembleShell(); }, [], 0.45);
          introTimeline.to({}, { duration: 0.01 }, 0.94);
        });
        gsap.timeline().to(progress, { value: 24, duration: 0.12, ease: 'none', onUpdate: updateProgress })
          .to(progress, { value: 64, duration: 0.2, ease: 'power1.out', onUpdate: updateProgress })
          .call(() => { reachedFontStage = true; self.open(); });
        const ready = document.fonts?.load ? document.fonts.load('400 48px "Tsing Text"', 'Tsing').catch(() => {}) : Promise.resolve();
        Promise.race([ready, new Promise((resolve) => { fontTimer = window.setTimeout(resolve, 550); })]).then(() => {
          if (!introActive || generation !== introGeneration) return;
          window.clearTimeout(fontTimer);
          fontSettled = true;
          self.open();
        });
      });
    }
    function setMotion(startHome = true) {
      const preserveInitialDial = initializing && bootPending && available && !reduced.matches && !userPaused && current === home;
      finishIntro(!preserveInitialDial);
      cancelChapter(true);
      cancelShell();
      enabled = available && !reduced.matches && !userPaused;
      root.dataset.motion = !available ? 'unavailable' : reduced.matches ? 'reduced' : userPaused ? 'paused' : 'gsap';
      root.dataset.motionState = enabled ? 'ready' : 'static';
      if (toggle) {
        toggle.hidden = false;
        toggle.disabled = !available || reduced.matches;
        toggle.textContent = enabled ? 'Motion on' : 'Motion off';
        toggle.setAttribute('aria-pressed', String(enabled));
        toggle.setAttribute('aria-label', reduced.matches ? 'Motion off: reduced motion preference is enabled' : enabled ? 'Pause decorative motion' : 'Enable decorative motion');
      }
      for (const control of replayControls) { control.hidden = false; control.disabled = !enabled; control.setAttribute('aria-disabled', String(!enabled)); }
      if (replayMotion) replayMotion.hidden = !enabled;
      if (current === home) {
        if (enabled && startHome) dial('start', 'motion-enabled');
        else if (!preserveInitialDial) dial('finish', 'motion-disabled');
      }
    }

    const weights = { 200: 'ExtraLight', 300: 'Light', 400: 'Regular', 500: 'Medium', 700: 'Bold', 800: 'ExtraBold', 900: 'Black' };
    for (const button of document.querySelectorAll('[data-hero-weight], [data-demo-weight]')) button.addEventListener('click', () => {
      const weight = Number(button.dataset.heroWeight || button.dataset.demoWeight);
      if (!weights[weight]) return;
      const frame = document.querySelector('.hero-frame');
      (frame || root).style.setProperty('--hero-weight', String(weight));
      for (const choice of document.querySelectorAll('[data-hero-weight]')) choice.setAttribute('aria-pressed', String(Number(choice.dataset.heroWeight) === weight));
      for (const label of document.querySelectorAll('.weight-readout, #hero-weight-label')) label.textContent = `${weights[weight]} / ${weight}`;
      if (button.hasAttribute('data-demo-weight')) {
        const select = document.getElementById('font-weight');
        if (select) { select.value = String(weight); select.dispatchEvent(new Event('change', { bubbles: true })); }
      }
    });

    if (screens.length) {
      const initial = getTarget();
      activate(initial.section);
      root.dataset.screens = 'ready';
      document.addEventListener('click', (event) => {
        if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || !(event.target instanceof Element)) return;
        const link = event.target.closest('a[href]');
        if (!link || link.hasAttribute('download') || (link.target && link.target !== '_self')) return;
        const url = new URL(link.href, location.href);
        if (url.origin !== location.origin || url.pathname !== location.pathname || url.search !== location.search || !url.hash) return;
        let id;
        try { id = decodeURIComponent(url.hash.slice(1)); } catch (_) { return; }
        const element = document.getElementById(id);
        const section = id === 'main' ? current : byScreen.get(id) || element?.closest('section[data-screen]');
        if (!section || !byScreen.has(section.id)) return;
        event.preventDefault();
        if (id !== 'main' && location.hash !== url.hash) {
          try { history.pushState(null, '', url.hash); } catch (_) { location.hash = url.hash; }
        }
        lastURL = location.href;
        switchScreen(section, { element: id === 'main' ? section : element, scroll: true, focus: !link.closest('.site-rail, .rail-nav') });
      });
      function followLocation() {
        if (lastURL === location.href) return;
        lastURL = location.href;
        const target = getTarget();
        const focused = current?.contains(document.activeElement);
        switchScreen(target.section, { element: target.element, scroll: 'hash', focus: Boolean(focused) });
      }
      window.addEventListener('popstate', followLocation);
      window.addEventListener('hashchange', followLocation);
      window.addEventListener('pageshow', (event) => {
        if (!event.persisted) return;
        finishIntro();
        const target = getTarget();
        activate(target.section);
        lastURL = location.href;
        dial('finish', 'history-restored');
      });
    }
    if (toggle) toggle.addEventListener('click', () => {
      userPaused = !userPaused;
      try { localStorage.setItem(preferenceKey, userPaused ? 'off' : 'on'); } catch (_) { /* The session toggle still works. */ }
      setMotion();
    });
    for (const control of replayControls) control.addEventListener('click', (event) => {
      event.preventDefault();
      if (!enabled) return;
      if (control.dataset.playing === 'true') { finishIntro(); return; }
      // Reassemble in place: the current chapter's text stays available.
      finishIntro(false);
      cancelChapter(true);
      if (current === home) enterCurrent(true);
      assembleShell();
    });
    if (replayMotion) replayMotion.addEventListener('click', () => enterCurrent());
    if (skipIntro) skipIntro.addEventListener('click', () => finishIntro());
    const preferenceChanged = () => setMotion();
    if (reduced.addEventListener) reduced.addEventListener('change', preferenceChanged);
    else reduced.addListener(preferenceChanged);
    document.addEventListener('focusin', (event) => {
      if (routingFocus) return;
      if (introActive && !boot?.contains(event.target)) finishIntro();
      if (current?.contains(event.target) && !pending && chapterContext) cancelChapter();
      if (event.target instanceof Element && event.target.closest('.site-rail, .rail-nav')) cancelShell();
    });
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && (introActive || shellTimeline?.isActive() || chapterTimeline?.isActive())) finishIntro();
      else if (introActive && ['ArrowDown', 'PageDown', 'End', ' '].includes(event.key)) finishIntro();
    });
    window.addEventListener('wheel', () => { if (introActive) finishIntro(); }, { passive: true });
    window.addEventListener('touchmove', () => { if (introActive) finishIntro(); }, { passive: true });
    window.addEventListener('pagehide', () => { finishIntro(); cancelChapter(true); cancelShell(); });
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) { finishIntro(); cancelChapter(true); cancelShell(); }
    });

    setMotion(false);
    initializing = false;
    const initialURL = location.href;
    window.addEventListener('load', () => {
      const target = getTarget();
      if (target.section && location.href === initialURL && target.section === target.element && matchMedia('(min-width: 861px)').matches) scrollToScreen(target.section, target.element, true);
    }, { once: true });
    const autoIntro = bootPending && enabled && current === home && !location.hash && navigationType !== 'back_forward' && scrollY < 10;
    try {
      if (autoIntro) startIntro();
      else {
        hideBoot();
        if (enabled && navigationType !== 'back_forward') {
          // Direct chapter links expose their heading and copy immediately;
          // peripheral rules, instruments and menu assemble afterwards.
          assembleShell();
          if (current === home) enterCurrent(true);
        } else dial('finish', 'static-initial');
      }
    } catch (error) {
      available = false;
      setMotion(false);
      console.warn('Tsing intro is unavailable; showing the static page.', error);
    }
    requestAnimationFrame(() => {
      if (current === home && !homeStarted && !introActive) dial(enabled ? 'start' : 'finish', 'initial-frame');
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initialize, { once: true });
  else initialize();
})();

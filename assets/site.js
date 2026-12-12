/* Tsing Text 1.010. All text stays in the current browser. */
(() => {
  'use strict';

  // The final family includes English letters, numbers and punctuation.
  const EXTENDED_CODEPOINTS = [
    0x00A0, 0x00A5, 0x00A9, 0x00F7, 0x2013, 0x2014, 0x2018,
    0x2019, 0x201C, 0x201D, 0x2026, 0x2212, 0x221E, 0x2248
  ];
  const CODEPOINTS = [
    ...Array.from({ length: 95 }, (_, index) => 0x20 + index),
    ...EXTENDED_CODEPOINTS
  ];
  const SUPPORTED = new Set(CODEPOINTS);
  const LOWERCASE_CODEPOINTS = Array.from({ length: 26 }, (_, index) => 0x61 + index);
  const DEFAULT_SAMPLE = 'JIANGXUE';
  const DEFAULT_WEIGHT = 400;
  const DEFAULT_TRACKING = 0;
  const DEFAULT_LEADING = 1.4;
  const MAX_CHARACTERS = 240;
  const WEIGHTS = { 200: 'ExtraLight', 300: 'Light', 400: 'Regular', 500: 'Medium', 700: 'Bold', 800: 'ExtraBold', 900: 'Black' };
  const codeLabel = (character) =>
    `U+${character.codePointAt(0).toString(16).toUpperCase().padStart(4, '0')}`;

  function initializeSoundtrack() {
    const audio = document.getElementById('soundtrack');
    const player = document.querySelector('.music-player');
    const toggle = document.getElementById('music-toggle');
    const label = document.getElementById('music-label');
    const slider = document.getElementById('music-seek');
    const time = document.getElementById('music-time');
    const status = document.getElementById('music-status');
    const dialog = document.getElementById('music-dialog');
    const embed = document.getElementById('music-embed');
    const autoplayInputs = new AbortController();
    const clock = seconds => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`;

    function updateTime() {
      const duration = audio.duration;
      const position = audio.currentTime;
      const ready = Number.isFinite(duration) && duration > 0 && !audio.error;
      slider.disabled = !ready;
      slider.max = ready ? String(Math.ceil(duration)) : '0';
      slider.value = String(Math.floor(position));
      time.textContent = clock(position);
      slider.setAttribute('aria-valuetext', ready ? `${clock(position)} / ${clock(duration)}` : '0:00');
      player.style.setProperty('--music-progress', ready ? `${100 * position / duration}%` : '0%');
    }

    function setState(state) {
      player.dataset.state = state;
      const active = state === 'playing' || state === 'loading';
      label.textContent = state === 'error' ? 'NETEASE ↗' : state === 'loading' ? 'LOADING' : 'PEARFISH';
      toggle.setAttribute('aria-label', state === 'error' ? 'Open NetEase music player' :
        active ? 'Pause background music' : 'Play background music');
      status.textContent = state === 'error' ? 'Audio unavailable. Open the NetEase player to listen.' : '';
    }

    function play() {
      audio.play().catch(error => {
        if (error.name === 'NotAllowedError') {
          if (audio.paused && !autoplayInputs.signal.aborted) {
            label.textContent = 'PLAY MUSIC';
            status.textContent = 'Click anywhere or press a key to start background music.';
          }
          return;
        }
        if (error.name === 'AbortError') return;
        autoplayInputs.abort();
        setState('error');
      });
    }

    function tryAutoplay(event) {
      if (!event.isTrusted || !audio.paused || audio.error) return;
      // The music button handles its own click and keyboard activation.
      if (toggle.contains(event.target) &&
          (event.type === 'click' || event.key === 'Enter' || event.key === ' ')) return;
      play();
    }

    const inputOptions = { capture: true, passive: true, signal: autoplayInputs.signal };
    document.addEventListener('pointermove', tryAutoplay, { ...inputOptions, once: true });
    document.addEventListener('click', tryAutoplay, inputOptions);
    document.addEventListener('keydown', tryAutoplay, inputOptions);
    audio.addEventListener('play', () => setState('loading'));
    audio.addEventListener('waiting', () => { if (!audio.paused) setState('loading'); });
    audio.addEventListener('playing', () => {
      autoplayInputs.abort();
      setState('playing');
    });
    audio.addEventListener('pause', () => { if (!audio.error) setState('paused'); });
    audio.addEventListener('error', () => { autoplayInputs.abort(); updateTime(); setState('error'); });
    for (const event of ['loadedmetadata', 'durationchange', 'timeupdate']) audio.addEventListener(event, updateTime);
    slider.addEventListener('input', () => {
      if (!slider.disabled) {
        audio.currentTime = Math.min(Number(slider.value), audio.duration);
        updateTime();
      }
    });

    toggle.addEventListener('click', () => {
      if (player.dataset.state === 'error') {
        if (typeof dialog.showModal !== 'function') {
          dialog.querySelector('a').click();
          return;
        }
        embed.src = embed.dataset.src;
        dialog.showModal();
      } else if (audio.paused) {
        play();
      } else {
        autoplayInputs.abort();
        audio.pause();
      }
    });
    document.getElementById('music-close').addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => {
      embed.removeAttribute('src');
      toggle.focus({ preventScroll: true });
    });
    play();
  }

  function initialize() {
    initializeSoundtrack();
    window.TsingCharacterAtlas?.mount(CODEPOINTS);
    const root = document.documentElement;
    const byId = (id) => document.getElementById(id);
    const input = byId('sample-input');
    const sample = byId('live-sample');
    const count = byId('sample-count');
    const notice = byId('input-notice');
    const themeToggle = byId('theme-toggle');
    const copyStatus = byId('copy-status');
    const weightControl = byId('font-weight');
    let copyStatusTimer;
    let latinFontState = 'loading';
    let selectedTextWeight = DEFAULT_WEIGHT;
    let fontLoadGeneration = 0;
    const fontLoadTimers = new Set();
    let sampleSizeCustomized = false;
    let responsiveSizeFrame;

    const menuToggle = byId('menu-toggle');
    const navigation = byId('main-nav');
    if (menuToggle && navigation) {
      const mobile = matchMedia('(max-width: 760px)');
      const atlas = document.querySelector('.repertoire');
      const rail = document.querySelector('.site-rail');
      const measurements = document.querySelector('.right-console');
      function arrangeMenu() {
        setMenu(false);
        if (atlas && rail && measurements) (mobile.matches ? measurements : rail).append(atlas);
      }
      function setMenu(open) {
        const restoreFocus = !open && mobile.matches && navigation.contains(document.activeElement);
        root.dataset.menu = open ? 'open' : 'closed';
        menuToggle.setAttribute('aria-expanded', String(open));
        if (restoreFocus) menuToggle.focus({ preventScroll: true });
      }
      arrangeMenu();
      menuToggle.addEventListener('click', () => setMenu(root.dataset.menu !== 'open'));
      navigation.addEventListener('click', event => {
        if (event.target.closest('a') && root.dataset.menu === 'open') setMenu(false);
      });
      document.addEventListener('keydown', event => {
        if (event.key === 'Escape' && root.dataset.menu === 'open' && !document.querySelector('dialog[open]')) {
          setMenu(false);
        }
      });
      mobile.addEventListener('change', arrangeMenu);
    }

    function notifyCopy(message) {
      if (!copyStatus) return;
      window.clearTimeout(copyStatusTimer);
      copyStatus.textContent = message;
      copyStatusTimer = window.setTimeout(() => {
        copyStatus.textContent = '';
      }, 5000);
    }

    function renderSample() {
      if (!input) return;
      const text = input.value;
      if (count) count.textContent = `${Array.from(text).length} / ${MAX_CHARACTERS}`;
      const fragment = document.createDocumentFragment();
      const unsupported = [];
      let unavailable = false;
      let supportedRun = '';
      const flushRun = () => {
        if (supportedRun) fragment.appendChild(document.createTextNode(supportedRun));
        supportedRun = '';
      };
      for (const character of text) {
        const supported = SUPPORTED.has(character.codePointAt(0));
        const fontUnavailable = latinFontState === 'error';
        if (/[\n\r\t]/.test(character) || (supported && !fontUnavailable)) {
          supportedRun += character;
        } else {
          flushRun();
          if (supported) unavailable = true;
          else unsupported.push(character);
          const reason = supported ? 'Font could not be loaded' : 'Character not included';
          const marker = document.createElement('span');
          marker.className = 'unsupported-character';
          marker.textContent = '□';
          marker.title = `${character} / ${codeLabel(character)} / ${reason}`;
          marker.setAttribute('role', 'img');
          marker.setAttribute('aria-label', `${codeLabel(character)}: ${reason}`);
          fragment.appendChild(marker);
        }
      }
      flushRun();
      if (sample) sample.replaceChildren(fragment);
      if (notice) {
        const messages = [];
        if (unsupported.length) messages.push(`${unsupported.length} unsupported character${unsupported.length === 1 ? '' : 's'} shown as boxes. This font contains English letters, numbers and punctuation.`);
        if (unavailable) messages.push('The selected font could not be loaded. Refresh the page to try again.');
        notice.textContent = messages.join(' ');
      }
      for (const preset of document.querySelectorAll('[data-sample]')) {
        preset.setAttribute('aria-pressed', String(preset.dataset.sample === text));
      }
    }

    const controls = [
      { id: 'font-size', output: 'font-size-value', property: '--sample-size', min: 12, max: 160, unit: 'px', decimals: 0 },
      { id: 'letter-spacing', output: 'letter-spacing-value', property: '--sample-tracking', min: -0.04, max: 0.16, unit: 'em', decimals: 3 },
      { id: 'line-height', output: 'line-height-value', property: '--sample-leading', min: 1, max: 2, unit: '', decimals: 2 }
    ];

    function applyControl(control, newValue) {
      const element = byId(control.id);
      if (!element) return;
      const raw = newValue === undefined ? Number(element.value) : newValue;
      if (!Number.isFinite(raw)) return;
      const value = Math.min(control.max, Math.max(control.min, raw));
      element.value = String(value);
      if (control.id === 'font-size') {
        for (const button of document.querySelectorAll('[data-size]')) button.setAttribute('aria-pressed', String(Number(button.dataset.size) === value));
      }
      root.style.setProperty(control.property, `${value}${control.unit}`);
      const output = byId(control.output);
      if (output) {
        const readable = Number(value.toFixed(control.decimals));
        output.textContent = `${readable}${control.unit ? ` ${control.unit}` : ''}`;
      }
    }

    function defaultSize() {
      const value = Number.parseFloat(getComputedStyle(root).getPropertyValue('--sample-default-size'));
      return Number.isFinite(value) ? value : 72;
    }

    function updateResponsiveSize() {
      if (sampleSizeCustomized) return;
      window.cancelAnimationFrame(responsiveSizeFrame);
      responsiveSizeFrame = window.requestAnimationFrame(() => {
        if (sampleSizeCustomized) return;
        const size = defaultSize();
        if (Number(byId('font-size')?.value) !== size) applyControl(controls[0], size);
      });
    }

    const schemeChoices = [...document.querySelectorAll('[data-scheme-choice]')];
    const schemeDialog = byId('scheme-dialog');
    const schemeOpen = byId('scheme-open');
    const systemPalette = byId('system-palette');

    function updateThemeControls() {
      const dark = root.dataset.theme === 'dark';
      if (systemPalette) systemPalette.textContent = tsingTheme.systemDark.matches ? 'Ink' : 'Paper';
      const themeMeta = document.querySelector('meta[name="theme-color"]');
      if (themeMeta) themeMeta.content = getComputedStyle(root).getPropertyValue('--paper').trim();
      if (themeToggle) {
        themeToggle.setAttribute('aria-pressed', String(dark));
        themeToggle.setAttribute('aria-label', dark ? 'Switch to light background' : 'Switch to dark background');
        themeToggle.textContent = dark ? 'Light' : 'Dark';
      }
      for (const choice of schemeChoices) {
        choice.setAttribute('aria-pressed', String(choice.dataset.schemeChoice === root.dataset.schemePreference));
      }
    }

    function setScheme(choice) {
      tsingTheme.select(choice);
      updateThemeControls();
    }

    if (input) input.addEventListener('input', renderSample);
    for (const control of controls) {
      const element = byId(control.id);
      if (element) element.addEventListener('input', () => {
        if (control.id === 'font-size') sampleSizeCustomized = true;
        applyControl(control);
      });
    }
    applyControl(controls[0], defaultSize());
    applyControl(controls[1], DEFAULT_TRACKING);
    applyControl(controls[2], DEFAULT_LEADING);
    window.addEventListener('resize', updateResponsiveSize, { passive: true });
    updateThemeControls();
    tsingTheme.systemDark.addEventListener('change', updateThemeControls);

    if (schemeDialog && schemeOpen && typeof schemeDialog.showModal === 'function') {
      schemeOpen.addEventListener('click', () => {
        schemeDialog.showModal();
        schemeChoices.find(choice => choice.getAttribute('aria-pressed') === 'true')?.focus();
      });
      byId('scheme-close')?.addEventListener('click', () => schemeDialog.close());
      schemeDialog.addEventListener('click', event => {
        if (event.target !== schemeDialog) return;
        const box = schemeDialog.getBoundingClientRect();
        if (event.clientX < box.left || event.clientX >= box.right || event.clientY < box.top || event.clientY >= box.bottom) {
          schemeDialog.close();
        }
      });
      for (const choice of schemeChoices) {
        choice.addEventListener('click', () => {
          setScheme(choice.dataset.schemeChoice);
          schemeDialog.close();
        });
      }
      schemeDialog.addEventListener('close', () => schemeOpen.focus({ preventScroll: true }));
    } else if (schemeOpen) {
      schemeOpen.hidden = true;
    }

    for (const button of document.querySelectorAll('[data-size]')) {
      button.addEventListener('click', () => {
        sampleSizeCustomized = true;
        applyControl(controls[0], Number(button.dataset.size));
      });
    }

    if (themeToggle) {
      themeToggle.addEventListener('click', () => setScheme(root.dataset.theme === 'dark' ? 'paper' : tsingTheme.lastDark));
    }

    for (const button of document.querySelectorAll('[data-sample]')) {
      button.addEventListener('click', () => {
        if (!input) return;
        input.value = (button.dataset.sample || '').slice(0, MAX_CHARACTERS);
        renderSample();
      });
    }

    const reset = byId('reset-sample');
    if (reset) {
      reset.addEventListener('click', () => {
        if (input) input.value = DEFAULT_SAMPLE;
        sampleSizeCustomized = false;
        applyControl(controls[0], defaultSize());
        applyControl(controls[1], DEFAULT_TRACKING);
        applyControl(controls[2], DEFAULT_LEADING);
        setScheme('system');
        selectedTextWeight = DEFAULT_WEIGHT;
        if (weightControl) weightControl.value = String(DEFAULT_WEIGHT);
        applyFontSelection();
        renderSample();
      });
    }

    function selectForManualCopy(element) {
      if (!element || typeof document.createRange !== 'function' || typeof window.getSelection !== 'function') return false;
      const selection = window.getSelection();
      if (!selection) return false;
      const range = document.createRange();
      range.selectNodeContents(element);
      selection.removeAllRanges();
      selection.addRange(range);
      return true;
    }

    async function copyText(text, element, label) {
      try {
        if (!navigator.clipboard || typeof navigator.clipboard.writeText !== 'function') throw new Error('Clipboard unavailable');
        await navigator.clipboard.writeText(text);
        notifyCopy(`Copied ${label}.`);
      } catch {
        let selected = false;
        try { selected = selectForManualCopy(element); } catch { /* Manual selection remains available. */ }
        notifyCopy(selected
          ? 'Text selected. Use your system copy shortcut or menu.'
          : 'Select the text and use your system copy shortcut or menu.');
      }
    }

    const grid = byId('glyph-grid');
    function renderLatinGlyphs() {
      if (!grid) return;
      const fragment = document.createDocumentFragment();
      const glyphGroup = (point) =>
        point >= 0x41 && point <= 0x5A ? 0 : LOWERCASE_CODEPOINTS.includes(point) ? 1
          : point >= 0x30 && point <= 0x39 ? 2 : point === 0x20 ? 4 : 3;
      const displayCodepoints = CODEPOINTS.filter((point) =>
        point !== 0x00A0
      ).sort((a, b) => glyphGroup(a) - glyphGroup(b) || a - b);
      for (const point of displayCodepoints) {
        const character = String.fromCodePoint(point);
        const label = point === 0x20 ? 'space' : character;
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'glyph';
        button.setAttribute('aria-label', `Copy ${label}, ${codeLabel(character)}`);
        button.title = `Copy ${label} / ${codeLabel(character)}`;
        const form = document.createElement('span');
        form.className = point === 0x20 ? 'glyph-form glyph-space' : 'glyph-form';
        form.textContent = point === 0x20 ? '␣' : character;
        form.setAttribute('aria-hidden', 'true');
        const code = document.createElement('span');
        code.className = 'glyph-code';
        code.textContent = codeLabel(character);
        code.setAttribute('aria-hidden', 'true');
        button.append(form, code);
        button.addEventListener('click', () => copyText(character, point === 0x20 ? null : form, code.textContent));
        fragment.appendChild(button);
      }
      grid.replaceChildren(fragment);
      grid.hidden = false;
      const fallback = byId('glyph-fallback');
      if (fallback) fallback.hidden = true;
    }
    const glyphCount = byId('glyph-count');
    if (glyphCount) glyphCount.textContent = String(CODEPOINTS.length);

    const coverageStatus = byId('coverage-status');

    const copyCSS = byId('copy-css');
    const snippet = byId('css-snippet');
    if (copyCSS && snippet) {
      copyCSS.addEventListener('click', () => copyText(snippet.textContent, snippet, 'CSS'));
    }

    function fontStatus(id, state, message) {
      const status = byId(id);
      if (status) {
        status.dataset.state = state;
        status.textContent = message;
      }
    }
    function watchFont(id, family, weight, text, label, generation, onChange) {
      const update = (state, message) => {
        if (generation !== fontLoadGeneration) return;
        fontStatus(id, state, message);
        if (onChange) onChange(state);
      };
      update('loading', `Loading ${label}…`);
      if (!document.fonts || typeof document.fonts.load !== 'function') {
        update('unknown', `${label}: font loading status unavailable`);
        return;
      }
      const timeout = window.setTimeout(() => {
        fontLoadTimers.delete(timeout);
        update('error', `${label} timed out. Refresh to retry.`);
      }, 20000);
      fontLoadTimers.add(timeout);
      Promise.resolve()
        .then(() => document.fonts.load(`${weight} 48px "${family}"`, text))
        .then((faces) => {
          if (!faces.length || faces.some((face) => face.status !== 'loaded')) throw new Error(`${family} ${weight} is unavailable`);
          update('ready', `${label} ready`);
        })
        .catch(() => update('error', `${label} failed to load. Refresh to retry.`))
        .finally(() => {
          window.clearTimeout(timeout);
          fontLoadTimers.delete(timeout);
        });
    }

    function applyFontSelection() {
      const requestedWeight = Number(weightControl?.value || DEFAULT_WEIGHT);
      if (WEIGHTS[requestedWeight]) selectedTextWeight = requestedWeight;
      const weight = selectedTextWeight;
      const style = WEIGHTS[weight];
      if (weightControl) weightControl.value = String(weight);
      root.style.setProperty('--sample-weight', String(weight));
      renderLatinGlyphs();
      const faceLabel = byId('sample-face-label');
      if (faceLabel) faceLabel.textContent = `TSING TEXT / ${style.toUpperCase()} ${weight}`;
      const help = byId('weight-help');
      if (help) help.textContent = `${style} / ${weight} / Seven real weights`;
      for (const extension of ['ttf', 'woff', 'woff2']) {
        const link = byId(`sample-download-${extension}`);
        if (!link) continue;
        const name = `TsingText-${style}.${extension}`;
        link.href = `fonts/${extension}/${name}?v=1.010-final`;
        link.download = name;
        link.setAttribute('aria-label', `Download Tsing Text ${style} ${extension.toUpperCase()}`);
      }
      if (coverageStatus) coverageStatus.textContent = `Tsing Text 1.010 / ${CODEPOINTS.length} characters`;
      fontLoadGeneration += 1;
      for (const timeout of fontLoadTimers) window.clearTimeout(timeout);
      fontLoadTimers.clear();
      const generation = fontLoadGeneration;
      watchFont('font-status', 'Tsing Text', weight, 'Tsing', style, generation, (state) => {
        latinFontState = state;
        renderSample();
      });
    }
    if (weightControl) weightControl.addEventListener('change', applyFontSelection);
    applyFontSelection();

    renderSample();
    root.classList.remove('no-js');
    root.classList.add('js');
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initialize, { once: true });
  } else {
    initialize();
  }
})();

(function () {
    var STORAGE_INTENSITY_KEY = 'soloThemeIntensity';

    // localStorage can throw (private mode, blocked cookies, full quota).
    // An uncaught throw here would stop the whole theme from booting.
    function storageGet(key) {
        try { return window.localStorage.getItem(key); } catch (e) { return null; }
    }
    function storageSet(key, value) {
        try { window.localStorage.setItem(key, value); } catch (e) { /* ignore */ }
    }

    function getStoredIntensity() {
        var stored = storageGet(STORAGE_INTENSITY_KEY);
        if (stored === 'calm' || stored === 'standard' || stored === 'intense') {
            return stored;
        }
        return null;
    }

    function getBaseProfile() {
        return document.body.getAttribute('data-page-profile') || 'standard';
    }

    function getActiveIntensity() {
        return getStoredIntensity() || getBaseProfile();
    }

    function getProfileSettings() {
        var profile = getActiveIntensity();
        if (profile === 'intense') {
            return { revealDelayStep: 24, revealDelayCap: 280, pulseMs: 1400 };
        }
        if (profile === 'calm') {
            return { revealDelayStep: 48, revealDelayCap: 420, pulseMs: 2400 };
        }
        return { revealDelayStep: 35, revealDelayCap: 360, pulseMs: 1800 };
    }

    function applyIntensityMode(mode) {
        document.body.setAttribute('data-animation-intensity', mode);
    }

    function applyRevealAnimations() {
        var settings = getProfileSettings();
        var revealTargets = document.querySelectorAll('.card, .stat-card, .table-responsive, .calendar-cell, .quest-item, .hud-status-panel');
        revealTargets.forEach(function (el, index) {
            if (!el.hasAttribute('data-animate')) {
                el.setAttribute('data-animate', 'rise');
                el.style.setProperty('--reveal-delay', String(Math.min(index * settings.revealDelayStep, settings.revealDelayCap)) + 'ms');
            }
        });

        if (!('IntersectionObserver' in window)) {
            revealTargets.forEach(function (el) {
                el.classList.add('is-visible');
            });
            return;
        }

        var observer = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.classList.add('is-visible');
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.12, rootMargin: '0px 0px -30px 0px' });

        revealTargets.forEach(function (el) {
            observer.observe(el);
        });

        window.setTimeout(function () {
            revealTargets.forEach(function (el) {
                if (!el.classList.contains('is-visible')) {
                    el.classList.add('is-visible');
                }
            });
        }, 1200);
    }

    function installButtonRipple() {
        document.addEventListener('click', function (event) {
            var button = event.target.closest('.btn');
            if (!button) {
                return;
            }

            var rect = button.getBoundingClientRect();
            var ripple = document.createElement('span');
            ripple.className = 'solo-ripple';
            ripple.style.left = String(event.clientX - rect.left) + 'px';
            ripple.style.top = String(event.clientY - rect.top) + 'px';
            button.appendChild(ripple);
            window.setTimeout(function () {
                ripple.remove();
            }, 680);
        });
    }

    function pulseMiniStats() {
        var settings = getProfileSettings();
        var stats = Array.prototype.slice.call(document.querySelectorAll('.hud-mini-stat'));
        if (!stats.length) {
            return;
        }
        if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
            return;
        }

        var index = 0;
        window.setInterval(function () {
            if (document.visibilityState !== 'visible') {
                return;
            }
            stats.forEach(function (item) {
                item.style.boxShadow = '';
                item.style.borderColor = '';
            });
            var current = stats[index % stats.length];
            current.style.boxShadow = '0 0 14px rgba(84, 206, 255, 0.22)';
            current.style.borderColor = 'rgba(116, 221, 255, 0.46)';
            index += 1;
        }, settings.pulseMs);
    }

    function installPageTransitionLoader() {
        var loader = document.getElementById('solo-page-loader');
        var loaderText = loader ? loader.querySelector('.solo-loader-text') : null;
        if (!loader) {
            return;
        }

        function getLoaderTextFromHref(href) {
            if (!href) {
                return 'System Sync...';
            }
            if (href === '/' || href.startsWith('/?')) {
                return 'Booting Command Center...';
            }
            if (href.startsWith('/calendar')) {
                return 'Loading Calendar Matrix...';
            }
            if (href.startsWith('/courses')) {
                return 'Compiling Course Intel...';
            }
            if (href.startsWith('/todos')) {
                return 'Syncing Quest Board...';
            }
            if (href.startsWith('/goals')) {
                return 'Scanning Growth Stats...';
            }
            if (href.startsWith('/assistant')) {
                return 'Linking Assistant Core...';
            }
            if (href.startsWith('/people')) {
                return 'Loading Contact Network...';
            }
            if (href.startsWith('/collaborations')) {
                return 'Syncing Guild Operations...';
            }
            if (href.startsWith('/resources')) {
                return 'Opening Inventory...';
            }
            if (href.startsWith('/year-planner')) {
                return 'Charting Annual Campaign...';
            }
            if (href.startsWith('/integrations')) {
                return 'Opening Uplink Array...';
            }
            if (href.startsWith('/home')) {
                return 'Prepping Household Ops...';
            }
            if (href.startsWith('/break')) {
                return 'Charging Summer Systems...';
            }
            return 'System Sync...';
        }

        function showLoader(message) {
            if (loaderText) {
                loaderText.textContent = message || 'System Sync...';
            }
            loader.classList.add('is-active');
            loader.setAttribute('aria-hidden', 'false');
        }

        window.addEventListener('beforeunload', function () {
            showLoader('System Sync...');
        });

        document.addEventListener('click', function (event) {
            var link = event.target.closest('a[href]');
            if (!link) {
                return;
            }

            var href = link.getAttribute('href') || '';
            var isHash = href.startsWith('#');
            var isNewTab = link.target === '_blank';
            var isExternal = /^https?:\/\//i.test(href) && !href.includes(window.location.host);
            var hasModifier = event.metaKey || event.ctrlKey || event.shiftKey || event.altKey;
            if (isHash || isNewTab || isExternal || hasModifier) {
                return;
            }

            showLoader(getLoaderTextFromHref(href));
        });

        window.setTimeout(function () {
            loader.classList.remove('is-active');
            loader.setAttribute('aria-hidden', 'true');
        }, 220);

        // Back/forward-cache restores must never leave the overlay stuck on.
        window.addEventListener('pageshow', function () {
            loader.classList.remove('is-active');
            loader.setAttribute('aria-hidden', 'true');
        });
    }

    function installIntensityControl() {
        var select = document.getElementById('solo-intensity-control');
        if (!select) {
            return;
        }

        var active = getActiveIntensity();
        select.value = active;
        applyIntensityMode(active);

        select.addEventListener('change', function () {
            var value = select.value;
            if (value !== 'calm' && value !== 'standard' && value !== 'intense') {
                value = 'standard';
            }
            storageSet(STORAGE_INTENSITY_KEY, value);
            applyIntensityMode(value);
        });
    }

    // .main-content has position:relative + z-index:1, which traps any modal
    // declared inside a page's content block in that stacking context. The
    // backdrop is appended to <body> at z-index 1050, so it ended up above the
    // modal: the screen dimmed and every click hit the backdrop. Moving each
    // modal to be a direct child of <body> puts it back above the backdrop.
    function portalModal(modal) {
        if (modal && modal.parentElement !== document.body) {
            document.body.appendChild(modal);
        }
    }

    function installModalPortal() {
        document.querySelectorAll('.modal').forEach(portalModal);
        // Catch modals added to the page later, just before they open.
        document.addEventListener('show.bs.modal', function (event) {
            portalModal(event.target);
        }, true);
    }

    // Pause every CSS animation while the window is minimised or hidden.
    function installVisibilityPause() {
        function sync() {
            document.documentElement.classList.toggle('solo-hidden', document.visibilityState !== 'visible');
        }
        document.addEventListener('visibilitychange', sync);
        sync();
    }

    // "+12 XP" pop-up after completing something (To-Do Hub, Daily Work...)
    window.soloXpToast = function (xp, label) {
        xp = Number(xp) || 0;
        if (xp <= 0) {
            return;
        }
        var stack = document.querySelector('.xp-toast-stack');
        if (!stack) {
            stack = document.createElement('div');
            stack.className = 'xp-toast-stack';
            document.body.appendChild(stack);
        }
        var toast = document.createElement('div');
        toast.className = 'xp-toast';
        toast.textContent = '+' + xp + ' XP';
        if (label) {
            var small = document.createElement('small');
            small.textContent = String(label).trim().slice(0, 60);
            toast.appendChild(small);
        }
        stack.appendChild(toast);
        window.setTimeout(function () { toast.remove(); }, 2800);
    };

    function bootSoloTheme() {
        installModalPortal();
        installVisibilityPause();
        document.body.classList.add('solo-ready');
        applyIntensityMode(getActiveIntensity());
        applyRevealAnimations();
        installButtonRipple();
        installPageTransitionLoader();
        installIntensityControl();
        pulseMiniStats();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', bootSoloTheme);
    } else {
        bootSoloTheme();
    }
})();

/**
 * PredictCare — animations.js
 * Handles all JS-powered animation behaviors:
 *  - Page load overlay
 *  - Button ripple clicks
 *  - Scroll-reveal observer
 *  - Staggered card entry
 *  - ML prediction loading overlay
 *  - Progress bar count-up on result page
 *  - Scroll-to-top button
 *  - Chatbot typing indicator
 *  - Form shake on invalid submit
 *  - Animated stat counters
 */

'use strict';

/* ──────────────────────────────────────────────────────────────
   1. PAGE LOAD OVERLAY
   ────────────────────────────────────────────────────────────── */
(function initPageLoader() {
    const loader = document.getElementById('pc-loader');
    if (!loader) return;

    // Hide loader once the page is fully painted
    window.addEventListener('load', () => {
        setTimeout(() => {
            loader.classList.add('hidden');
        }, 600); // small grace period so the animation feels intentional
    });
})();


/* ──────────────────────────────────────────────────────────────
   2. BUTTON RIPPLE EFFECT
   ────────────────────────────────────────────────────────────── */
(function initRipple() {
    document.addEventListener('click', function (e) {
        const btn = e.target.closest('.btn');
        if (!btn || btn.disabled) return;

        const rect = btn.getBoundingClientRect();
        const size = Math.max(rect.width, rect.height);
        const x = e.clientX - rect.left - size / 2;
        const y = e.clientY - rect.top - size / 2;

        const ripple = document.createElement('span');
        ripple.className = 'ripple';
        ripple.style.cssText = `width:${size}px;height:${size}px;left:${x}px;top:${y}px`;

        btn.appendChild(ripple);
        ripple.addEventListener('animationend', () => ripple.remove());
    });
})();


/* ──────────────────────────────────────────────────────────────
   3. SCROLL REVEAL (IntersectionObserver)
   ────────────────────────────────────────────────────────────── */
(function initScrollReveal() {
    const elements = document.querySelectorAll('[data-scroll]');
    if (!elements.length) return;

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('in-view');
                observer.unobserve(entry.target); // trigger once
            }
        });
    }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });

    elements.forEach(el => observer.observe(el));
})();


/* ──────────────────────────────────────────────────────────────
   4. STAGGERED CARD ENTRY on load
   ────────────────────────────────────────────────────────────── */
(function initStaggeredCards() {
    const items = document.querySelectorAll('.stagger-item');
    items.forEach((item, i) => {
        setTimeout(() => {
            item.classList.add('animated');
            item.style.animationDelay = `${i * 0.08}s`;
        }, 100 + i * 80);
    });
})();


/* ──────────────────────────────────────────────────────────────
   5. ML PREDICTION LOADING OVERLAY
   Attach to the predict form — shows spinner + progress bar
   ────────────────────────────────────────────────────────────── */
(function initPredictLoader() {
    const form = document.querySelector('form[action="/predict"]');
    const overlay = document.getElementById('predict-loader');
    if (!form || !overlay) return;

    const statusEl = overlay.querySelector('.predict-status');
    const messages = [
        'Analyzing symptoms',
        'Running ML models',
        'Calculating confidence',
        'Preparing results',
    ];
    let msgIdx = 0;

    form.addEventListener('submit', function (e) {
        // Only show if at least one symptom is checked
        const checked = form.querySelectorAll('input[type="checkbox"]:checked');
        if (!checked.length) return; // let native validation handle it

        overlay.classList.add('active');

        // Cycle through status messages
        if (statusEl) {
            statusEl.innerHTML = messages[0] + '<span class="typing-dots"><span></span><span></span><span></span></span>';
            const interval = setInterval(() => {
                msgIdx = (msgIdx + 1) % messages.length;
                statusEl.innerHTML = messages[msgIdx] + '<span class="typing-dots"><span></span><span></span><span></span></span>';
            }, 700);

            // Clear interval if page navigates away
            window.addEventListener('beforeunload', () => clearInterval(interval));
        }
    });
})();


/* ──────────────────────────────────────────────────────────────
   6. RESULT PAGE — animate progress bar + badge stagger
   ────────────────────────────────────────────────────────────── */
(function initResultAnimations() {
    // Animate confidence progress bar to actual width
    const bar = document.querySelector('.progress-bar');
    if (bar) {
        const target = bar.getAttribute('aria-valuenow') || bar.style.width;
        bar.style.width = '0%';
        bar.classList.add('progress-bar-animated-custom');

        requestAnimationFrame(() => {
            setTimeout(() => {
                bar.style.transition = 'width 1.2s cubic-bezier(0.4, 0, 0.2, 1)';
                bar.style.width = target + (String(target).includes('%') ? '' : '%');
            }, 400);
        });
    }

    // Stagger symptom badges
    const badges = document.querySelectorAll('.badge.rounded-pill');
    badges.forEach((badge, i) => {
        badge.style.opacity = '0';
        badge.style.transform = 'translateY(10px)';
        badge.style.transition = `opacity 0.4s ease ${0.3 + i * 0.07}s, transform 0.4s ease ${0.3 + i * 0.07}s`;
        setTimeout(() => {
            badge.style.opacity = '1';
            badge.style.transform = 'translateY(0)';
        }, 50);
    });
})();


/* ──────────────────────────────────────────────────────────────
   7. SCROLL-TO-TOP BUTTON
   ────────────────────────────────────────────────────────────── */
(function initScrollTop() {
    const btn = document.getElementById('scroll-top-btn');
    if (!btn) return;

    window.addEventListener('scroll', () => {
        if (window.scrollY > 300) {
            btn.classList.add('visible');
        } else {
            btn.classList.remove('visible');
        }
    });

    btn.addEventListener('click', () => {
        window.scrollTo({ top: 0, behavior: 'smooth' });
    });
})();


/* ──────────────────────────────────────────────────────────────
   8. FORM SHAKE on invalid submit
   ────────────────────────────────────────────────────────────── */
(function initFormShake() {
    document.querySelectorAll('form').forEach(form => {
        form.addEventListener('submit', function () {
            const invalids = form.querySelectorAll(':invalid');
            invalids.forEach(el => {
                el.classList.remove('shake');
                void el.offsetWidth; // reflow to restart animation
                el.classList.add('shake');
                el.addEventListener('animationend', () => el.classList.remove('shake'), { once: true });
            });
        });
    });
})();


/* ──────────────────────────────────────────────────────────────
   9. ANIMATED STAT COUNTERS (for stats.html)
   Add data-count="TARGET_NUMBER" to any element
   ────────────────────────────────────────────────────────────── */
(function initCounters() {
    const counters = document.querySelectorAll('[data-count]');
    if (!counters.length) return;

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (!entry.isIntersecting) return;
            const el = entry.target;
            const target = +el.getAttribute('data-count');
            const duration = 1400;
            const start = performance.now();

            function update(timestamp) {
                const progress = Math.min((timestamp - start) / duration, 1);
                // Ease-out cubic
                const eased = 1 - Math.pow(1 - progress, 3);
                el.textContent = Math.floor(eased * target).toLocaleString();
                if (progress < 1) requestAnimationFrame(update);
                else el.textContent = target.toLocaleString();
            }

            requestAnimationFrame(update);
            observer.unobserve(el);
        });
    }, { threshold: 0.5 });

    counters.forEach(el => observer.observe(el));
})();


/* ──────────────────────────────────────────────────────────────
   10. CHATBOT — enhance typing indicator
   Replace "Thinking..." text with animated dots
   ────────────────────────────────────────────────────────────── */
(function enhanceChatbotTyping() {
    // Extend the global createChatLi if it exists (defined in chatbot.js)
    // We hook into DOM mutations to replace "Thinking..." with animated dots

    const chatbox = document.querySelector('.chatbox');
    if (!chatbox) return;

    const mo = new MutationObserver(mutations => {
        mutations.forEach(m => {
            m.addedNodes.forEach(node => {
                if (node.nodeType !== 1) return;
                const p = node.querySelector('p');
                if (p && p.textContent.trim() === 'Thinking...') {
                    p.innerHTML = '<span class="thinking-dots"><span></span><span></span><span></span></span>';
                }
            });
        });
    });

    mo.observe(chatbox, { childList: true });
})();


/* ──────────────────────────────────────────────────────────────
   11. NAVBAR active link highlight
   ────────────────────────────────────────────────────────────── */
(function setActiveNavLink() {
    const path = window.location.pathname;
    document.querySelectorAll('.nav-link').forEach(link => {
        const href = link.getAttribute('href');
        if (href && href !== '/' && path.startsWith(href)) {
            link.classList.add('active');
            link.style.color = '#ffd700';
        } else if (href === '/' && path === '/') {
            link.classList.add('active');
            link.style.color = '#ffd700';
        }
    });
})();


/* ──────────────────────────────────────────────────────────────
   12. ACCORDION / COLLAPSE smooth indicator (Bootstrap)
   ────────────────────────────────────────────────────────────── */
(function initCollapseIcon() {
    document.querySelectorAll('[data-bs-toggle="collapse"]').forEach(btn => {
        const icon = btn.querySelector('i');
        if (!icon) return;
        btn.addEventListener('click', () => {
            icon.style.transition = 'transform 0.3s ease';
            const expanded = btn.getAttribute('aria-expanded') === 'true';
            icon.style.transform = expanded ? 'rotate(0deg)' : 'rotate(180deg)';
        });
    });
})();


/* ──────────────────────────────────────────────────────────────
   13. NAVBAR COMPACT ON SCROLL
   Adds .scrolled class so CSS shrinks the nav padding
   ────────────────────────────────────────────────────────────── */
(function initNavbarCompact() {
    const navbar = document.querySelector('.navbar');
    if (!navbar) return;

    const THRESHOLD = 60;

    window.addEventListener('scroll', () => {
        if (window.scrollY > THRESHOLD) {
            navbar.classList.add('scrolled');
        } else {
            navbar.classList.remove('scrolled');
        }
    }, { passive: true });
})();


/* ──────────────────────────────────────────────────────────────
   14. PREDICT SUBMIT BUTTON — loading state text
   Adds spinner text to the Analyze Symptoms button
   ────────────────────────────────────────────────────────────── */
(function initPredictButtonState() {
    const btn = document.getElementById('predict-submit-btn');
    const form = btn ? btn.closest('form') : null;
    if (!btn || !form) return;

    form.addEventListener('submit', function () {
        const checked = form.querySelectorAll('input[type="checkbox"]:checked');
        if (!checked.length) return;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Analyzing…';
        btn.disabled = true;
    });
})();


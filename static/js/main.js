/* ==========================================================================
   Malandula Enterprise & General Supplies - site interactions
   ========================================================================== */
(function () {
    'use strict';

    var prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    /* ------------------------------------------------------------------
       Sticky navbar state
       ------------------------------------------------------------------ */
    var navbar = document.getElementById('mainNavbar');
    var backToTop = document.getElementById('backToTop');

    function onScroll() {
        var scrolled = window.scrollY > 24;

        if (navbar) {
            navbar.classList.toggle('scrolled', scrolled);
        }
        if (backToTop) {
            backToTop.classList.toggle('show', window.scrollY > 500);
        }
    }

    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();

    /* Move keyboard and screen-reader focus to server-side form errors. */
    var errorSummary = document.querySelector('.form-error-summary');
    if (errorSummary) {
        errorSummary.focus();
    }

    if (backToTop) {
        backToTop.addEventListener('click', function () {
            window.scrollTo({
                top: 0,
                behavior: prefersReducedMotion ? 'auto' : 'smooth'
            });
        });
    }

    /* ------------------------------------------------------------------
       Scroll reveal animations
       ------------------------------------------------------------------ */
    var revealItems = Array.prototype.slice.call(document.querySelectorAll('.reveal'));

    if (revealItems.length) {
        if (prefersReducedMotion || !('IntersectionObserver' in window)) {
            revealItems.forEach(function (el) {
                el.classList.add('is-visible');
            });
        } else {
            var revealObserver = new IntersectionObserver(function (entries, observer) {
                entries.forEach(function (entry) {
                    if (!entry.isIntersecting) {
                        return;
                    }
                    entry.target.classList.add('is-visible');
                    observer.unobserve(entry.target);
                });
            }, {
                threshold: 0.12,
                rootMargin: '0px 0px -60px 0px'
            });

            revealItems.forEach(function (el, index) {
                // Stagger items that share a row/section for a softer entrance.
                if (el.dataset.delay) {
                    el.style.transitionDelay = el.dataset.delay + 'ms';
                } else if (el.parentElement) {
                    var siblings = Array.prototype.filter.call(
                        el.parentElement.children,
                        function (child) { return child.classList.contains('reveal'); }
                    );
                    if (siblings.length > 1) {
                        var position = siblings.indexOf(el);
                        el.style.transitionDelay = Math.min(position * 70, 350) + 'ms';
                    }
                }
                revealObserver.observe(el);
            });
        }
    }

    /* ------------------------------------------------------------------
       Quantity steppers
       ------------------------------------------------------------------ */
    document.querySelectorAll('[data-quantity]').forEach(function (group) {
        var input = group.querySelector('[data-qty-input]');
        var minus = group.querySelector('[data-qty-minus]');
        var plus = group.querySelector('[data-qty-plus]');

        if (!input) {
            return;
        }

        function clamp(value) {
            var min = parseInt(input.getAttribute('min'), 10);
            var max = parseInt(input.getAttribute('max'), 10);

            if (isNaN(min)) { min = 1; }
            if (isNaN(max)) { max = 999; }
            if (max < min) { max = min; }

            return Math.max(min, Math.min(max, value));
        }

        function setValue(value) {
            input.value = clamp(value);
            input.dispatchEvent(new Event('change', { bubbles: true }));
        }

        if (minus) {
            minus.addEventListener('click', function () {
                setValue((parseInt(input.value, 10) || 0) - 1);
            });
        }

        if (plus) {
            plus.addEventListener('click', function () {
                setValue((parseInt(input.value, 10) || 0) + 1);
            });
        }

        input.addEventListener('change', function () {
            input.value = clamp(parseInt(input.value, 10) || 0);
        });
    });

    /* ------------------------------------------------------------------
       Auto-submit selects (shop sorting)
       ------------------------------------------------------------------ */
    document.querySelectorAll('select.auto-submit').forEach(function (select) {
        select.addEventListener('change', function () {
            if (select.form) {
                select.form.submit();
            }
        });
    });

    /* ------------------------------------------------------------------
       Auto-submit cart quantity forms after stepper changes
       ------------------------------------------------------------------ */
    document.querySelectorAll('[data-cart-update]').forEach(function (form) {
        var input = form.querySelector('[data-qty-input]');
        if (!input) {
            return;
        }

        var timer = null;
        input.addEventListener('change', function () {
            window.clearTimeout(timer);
            timer = window.setTimeout(function () {
                if (form.requestSubmit) {
                    form.requestSubmit();
                } else {
                    form.submit();
                }
            }, 250);
        });
    });

    /* ------------------------------------------------------------------
       Close the mobile menu after tapping a link
       ------------------------------------------------------------------ */
    var navCollapse = document.getElementById('mainNav');
    if (navCollapse && window.bootstrap) {
        navCollapse.querySelectorAll('a[href]').forEach(function (link) {
            link.addEventListener('click', function () {
                if (window.innerWidth < 992 && navCollapse.classList.contains('show')) {
                    window.bootstrap.Collapse.getOrCreateInstance(navCollapse).hide();
                }
            });
        });
    }

    /* ------------------------------------------------------------------
       Smooth-scroll in-page anchors with sticky-nav offset
       ------------------------------------------------------------------ */
    document.querySelectorAll('a[href^="#"]').forEach(function (link) {
        link.addEventListener('click', function (event) {
            var id = link.getAttribute('href');
            if (!id || id === '#') {
                return;
            }

            var target = document.querySelector(id);
            if (!target) {
                return;
            }

            event.preventDefault();
            var offset = navbar ? navbar.offsetHeight + 16 : 16;
            var top = target.getBoundingClientRect().top + window.scrollY - offset;

            window.scrollTo({
                top: top,
                behavior: prefersReducedMotion ? 'auto' : 'smooth'
            });
        });
    });

    /* ------------------------------------------------------------------
       Mark the current year in any [data-year] node
       ------------------------------------------------------------------ */
    document.querySelectorAll('[data-year]').forEach(function (el) {
        el.textContent = new Date().getFullYear();
    });
})();

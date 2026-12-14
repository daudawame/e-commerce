/* ==========================================================================
   Malandula Enterprise — business activities photo gallery lightbox
   ========================================================================== */
(function () {
    'use strict';

    var lightbox = document.getElementById('galleryLightbox');
    if (!lightbox) {
        return;
    }

    var image = lightbox.querySelector('[data-lightbox-image]');
    var title = lightbox.querySelector('[data-lightbox-title]');
    var description = lightbox.querySelector('[data-lightbox-description]');
    var category = lightbox.querySelector('[data-lightbox-category]');
    var counter = lightbox.querySelector('[data-lightbox-counter]');
    var closeButton = lightbox.querySelector('.gallery-lightbox-close');
    var previousButton = lightbox.querySelector('[data-lightbox-prev]');
    var nextButton = lightbox.querySelector('[data-lightbox-next]');
    var focusable = [closeButton, previousButton, nextButton].filter(Boolean);

    var triggers = [];
    var currentIndex = -1;
    var lastFocused = null;

    function refreshTriggers() {
        triggers = Array.prototype.slice.call(
            document.querySelectorAll('[data-lightbox-trigger]')
        );
    }

    function animateIn() {
        if (
            typeof lightbox.animate !== 'function'
            || window.matchMedia('(prefers-reduced-motion: reduce)').matches
        ) {
            return;
        }
        lightbox.animate(
            [{ opacity: 0 }, { opacity: 1 }],
            { duration: 180, easing: 'ease-out' }
        );
    }

    function render(index) {
        if (!triggers.length) {
            return;
        }

        currentIndex = (index + triggers.length) % triggers.length;
        var trigger = triggers[currentIndex];
        var src = trigger.getAttribute('data-src') || '';
        var photoTitle = trigger.getAttribute('data-title') || '';
        var photoDescription = trigger.getAttribute('data-description') || '';
        var photoCategory = trigger.getAttribute('data-category') || '';

        image.src = src;
        image.alt = photoTitle;
        title.textContent = photoTitle;
        description.textContent = photoDescription;
        description.hidden = !photoDescription;
        category.textContent = photoCategory;
        category.hidden = !photoCategory;
        counter.textContent = triggers.length > 1
            ? (currentIndex + 1) + ' / ' + triggers.length
            : '';

        previousButton.hidden = triggers.length < 2;
        nextButton.hidden = triggers.length < 2;
    }

    function open(index, trigger) {
        refreshTriggers();
        if (!triggers.length) {
            return;
        }

        lastFocused = trigger;
        render(index);
        lightbox.hidden = false;
        document.body.classList.add('gallery-lightbox-open');
        animateIn();
        if (closeButton) {
            closeButton.focus();
        }
    }

    function close() {
        if (lightbox.hidden) {
            return;
        }

        lightbox.hidden = true;
        image.removeAttribute('src');
        document.body.classList.remove('gallery-lightbox-open');
        currentIndex = -1;

        if (lastFocused && document.contains(lastFocused)) {
            lastFocused.focus();
        }
        lastFocused = null;
    }

    function move(step) {
        if (lightbox.hidden || currentIndex < 0) {
            return;
        }
        render(currentIndex + step);
    }

    document.addEventListener('click', function (event) {
        var target = event.target;

        var trigger = target.closest('[data-lightbox-trigger]');
        if (trigger) {
            refreshTriggers();
            open(triggers.indexOf(trigger), trigger);
            return;
        }

        if (target.closest('[data-lightbox-close]')) {
            close();
            return;
        }

        if (target.closest('[data-lightbox-prev]')) {
            move(-1);
            return;
        }

        if (target.closest('[data-lightbox-next]')) {
            move(1);
        }
    });

    document.addEventListener('keydown', function (event) {
        if (lightbox.hidden) {
            return;
        }

        if (event.key === 'Escape') {
            event.preventDefault();
            close();
        } else if (event.key === 'ArrowLeft') {
            event.preventDefault();
            move(-1);
        } else if (event.key === 'ArrowRight') {
            event.preventDefault();
            move(1);
        } else if (event.key === 'Tab' && focusable.length) {
            var visible = focusable.filter(function (element) {
                return !element.hidden;
            });
            if (!visible.length) {
                return;
            }
            var first = visible[0];
            var last = visible[visible.length - 1];
            if (event.shiftKey && document.activeElement === first) {
                event.preventDefault();
                last.focus();
            } else if (!event.shiftKey && document.activeElement === last) {
                event.preventDefault();
                first.focus();
            }
        }
    });
}());

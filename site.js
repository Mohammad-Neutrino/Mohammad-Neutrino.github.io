// Shared navigation and image preview behavior.
const header = document.querySelector('.site-header');
const menu = header?.querySelector('.menu');
const nav = header?.querySelector('nav');
const mobile = window.matchMedia('(max-width: 800px)');
const main = document.querySelector('main');
const skipLink = document.querySelector('.skip-link');

if (main && skipLink) {
    main.id ||= 'main-content';
    main.tabIndex = -1;
    skipLink.href = `#${main.id}`;
    skipLink.addEventListener('click', () => main.focus());
}

if (location.pathname.startsWith('/posts/')) {
    nav?.querySelector('[aria-current="page"]')?.setAttribute('aria-current', 'location');
}

if (menu && nav) {
    const setMenu = (open, restoreFocus = false) => {
        nav.classList.toggle('open', open);
        menu.setAttribute('aria-expanded', String(open));
        if (restoreFocus) menu.focus();
    };

    menu.addEventListener('click', () => setMenu(!nav.classList.contains('open')));
    nav.addEventListener('click', event => {
        if (event.target.closest('a')) setMenu(false);
    });
    document.addEventListener('click', event => {
        if (!header.contains(event.target)) setMenu(false);
    });
    header.addEventListener('focusout', event => {
        if (event.relatedTarget && !header.contains(event.relatedTarget)) setMenu(false);
    });
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape' && nav.classList.contains('open')) {
            setMenu(false, true);
        }
    });
    mobile.addEventListener('change', () => setMenu(false));
    header.classList.add('navigation-ready');
}

const lightbox = document.getElementById('lightbox');
if (lightbox && typeof lightbox.showModal === 'function') {
    const img = lightbox.querySelector('img');
    const closeButton = lightbox.querySelector('.lightbox-close');
    let opener = null;

    for (const link of document.querySelectorAll('a.zoomable')) {
        link.setAttribute('aria-haspopup', 'dialog');
        link.addEventListener('click', event => {
            if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || lightbox.open) return;
            event.preventDefault();
            opener = link;
            img.src = link.href;
            img.alt = link.querySelector('img')?.alt || 'Enlarged image';
            lightbox.showModal();
            document.documentElement.classList.add('image-preview-open');
            closeButton.focus();
        });
    }

    closeButton.addEventListener('click', () => lightbox.close());
    lightbox.addEventListener('click', event => {
        if (event.target === lightbox) lightbox.close();
    });
    lightbox.addEventListener('keydown', event => {
        // The close button is the only interactive element in the dialog.
        if (event.key === 'Tab') {
            event.preventDefault();
            closeButton.focus();
        }
    });
    lightbox.addEventListener('close', () => {
        document.documentElement.classList.remove('image-preview-open');
        img.removeAttribute('src');
        img.alt = '';
        opener?.focus({preventScroll: true});
        opener = null;
    });
}

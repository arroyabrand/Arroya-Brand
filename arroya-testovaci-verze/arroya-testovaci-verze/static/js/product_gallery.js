(() => {
    document.querySelectorAll('[data-gallery]').forEach((gallery) => {
        let images = [];
        try { images = JSON.parse(gallery.dataset.images || '[]'); } catch (_) { images = []; }
        if (!images.length) return;
        const image = gallery.querySelector('[data-gallery-image]');
        const galleryScope = gallery.closest('.pd-left, .product-card-shell') || gallery;
        const count = galleryScope.querySelector('[data-gallery-count]');
        let active = 0;
        const show = (index) => {
            active = (index + images.length) % images.length;
            if (image) image.src = images[active];
            if (count) count.textContent = `${active + 1} / ${images.length}`;
            galleryScope.querySelectorAll('[data-gallery-thumb]').forEach((thumb) => {
                thumb.classList.toggle('is-active', Number(thumb.dataset.galleryThumb) === active);
            });
        };
        const previous = galleryScope.querySelector('[data-gallery-prev]');
        const next = galleryScope.querySelector('[data-gallery-next]');
        if (previous) previous.addEventListener('click', (event) => { event.preventDefault(); event.stopPropagation(); show(active - 1); });
        if (next) next.addEventListener('click', (event) => { event.preventDefault(); event.stopPropagation(); show(active + 1); });
        galleryScope.querySelectorAll('[data-gallery-thumb]').forEach((thumb) => {
            thumb.addEventListener('click', (event) => { event.stopPropagation(); show(Number(thumb.dataset.galleryThumb)); });
        });
        show(0);
    });

    document.querySelectorAll('[data-card-href]').forEach((card) => {
        const navigate = (event) => {
            if (event.target.closest('button, a')) return;
            window.location.href = card.dataset.cardHref;
        };
        card.addEventListener('click', navigate);
        card.addEventListener('keydown', (event) => {
            if (event.key === 'Enter' || event.key === ' ') {
                event.preventDefault();
                window.location.href = card.dataset.cardHref;
            }
        });
    });
})();

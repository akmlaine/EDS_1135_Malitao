const drawer = document.querySelector('#mobile-menu');
const opener = document.querySelector('#open-menu');
opener.addEventListener('click', () => drawer.showModal());
drawer.querySelector('[data-close-menu]').addEventListener('click', () => drawer.close());
drawer.addEventListener('click', event => {
    const link = event.target.closest('a[href]');
    if (link && link.hash && link.pathname === location.pathname) drawer.close();
    if (event.target === drawer && event.clientX >= drawer.getBoundingClientRect().right) drawer.close();
});
window.matchMedia('(min-width: 801px)').addEventListener('change', event => {
    if (event.matches && drawer.open) drawer.close();
});

if ('IntersectionObserver' in window) {
    const reveal = new IntersectionObserver(entries => {
        for (const entry of entries) {
            if (entry.isIntersecting) {
                entry.target.classList.add('reveal-in');
                reveal.unobserve(entry.target);
            }
        }
    }, { threshold: 0 });
    document.querySelectorAll('[data-reveal]').forEach(element => reveal.observe(element));
}

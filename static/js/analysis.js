// With scripting disabled the same navigation jumps between fully visible sections.
const navigation = document.querySelector('.report-nav');
const views = Array.from(document.querySelectorAll('[data-view]'));
function showView() {
    const selected = views.find(view => '#' + view.id === location.hash) || views[0];
    for (const view of views) view.hidden = view !== selected;
    for (const link of navigation.querySelectorAll('a')) {
        if (link.hash === '#' + selected.id) link.setAttribute('aria-current', 'location');
        else link.removeAttribute('aria-current');
    }
}
navigation.addEventListener('click', event => {
    const link = event.target.closest('a');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (link.hash !== location.hash) history.pushState(null, '', link.hash);
    showView();
});
window.addEventListener('popstate', showView);
window.addEventListener('hashchange', showView);
showView();

const monthSelect = document.querySelector('#plot-month');
if (monthSelect && monthSelect.options.length) {
    const plot = document.querySelector('.season-line');
    const points = Array.from(plot.querySelectorAll('.trend-point'));
    const inspector = document.querySelector('.month-inspector');
    function displayMonth() {
        const option = monthSelect.selectedOptions[0];
        inspector.querySelector('.month-mean').textContent = option.dataset.mean + ' °C';
        inspector.querySelector('.month-count').textContent = option.dataset.count + ' readings';
        for (const point of points) {
            point.classList.toggle('selected', point.dataset.month === option.value);
        }
    }
    function inspectAt(event) {
        const bounds = plot.getBoundingClientRect();
        const month = String(Math.max(1, Math.min(12, Math.round(11 * (event.clientX - bounds.left) / bounds.width) + 1)));
        if (month !== monthSelect.value && points.some(point => point.dataset.month === month)) {
            monthSelect.value = month;
            displayMonth();
        }
    }
    plot.addEventListener('pointermove', event => {
        if (event.pointerType === 'mouse') inspectAt(event);
    });
    plot.addEventListener('click', inspectAt);
    monthSelect.addEventListener('change', displayMonth);
    displayMonth();
    inspector.hidden = false;
}

// The decorative field uses a repeatable pattern and only repaints on resize.
const canvas = document.querySelector('.sampling-field');
const context = canvas.getContext('2d');
if (context) {
    const colors = ['#a0bddd', '#97c8ad', '#82a9c7', '#c1b4d9', '#d4d0ca'];
    function drawField() {
        const { width, height } = canvas.getBoundingClientRect();
        const ratio = Math.min(window.devicePixelRatio || 1, 2);
        canvas.width = Math.round(width * ratio);
        canvas.height = Math.round(height * ratio);
        context.setTransform(ratio, 0, 0, ratio, 0, 0);
        let seed = 73;
        function next() {
            seed = (seed * 16807) % 2147483647;
            return seed / 2147483647;
        }
        for (let i = 0; i < Math.ceil(width * height / 6200); i++) {
            const x = next(), y = next();
            const size = 3 + next() * 2;
            context.fillStyle = colors[Math.floor(next() * colors.length)];
            if (x > .19 && x < .81 && y > .15 && y < .81) continue;
            context.globalAlpha = .45 + next() * .35;
            context.fillRect(Math.floor(width * x / 7) * 7, Math.floor(height * y / 7) * 7, size, size);
        }
    }
    drawField();
    new ResizeObserver(drawField).observe(canvas);
}

const visitDemo = document.querySelector('.visit-demo');
const temperatureInput = visitDemo.querySelector('#visit-temperature');
function updateVisit() {
    const next = temperatureInput.valueAsNumber;
    const rate = (next - 16) / 4;
    const direction = rate < 0 ? 'Cooling' : rate > 0 ? 'Warming' : 'Unchanged';
    visitDemo.dataset.state = direction.toLowerCase();
    visitDemo.querySelector('[data-visit-value]').textContent = String(next);
    visitDemo.querySelector('[data-visit-meter]').style.setProperty('--level', (100 * next / 24) + '%');
    visitDemo.querySelector('[data-direction]').textContent = direction;
    visitDemo.querySelector('[data-rate]').textContent = (rate < 0 ? '−' : rate > 0 ? '+' : '') + Math.abs(rate).toFixed(2);
    temperatureInput.setAttribute('aria-valuetext', next + ' degrees Celsius');
}
temperatureInput.addEventListener('input', updateVisit);
updateVisit();
visitDemo.querySelector('.visit-control').hidden = false;

document.addEventListener('DOMContentLoaded', () => {
    // Mobile Menu Toggle
    const toggleBtn = document.getElementById('mobileToggle');
    const navLinks = document.getElementById('navLinks');
    if (toggleBtn && navLinks) {
        toggleBtn.addEventListener('click', () => {
            navLinks.classList.toggle('show');
        });
    }

    // Dynamic Booking Price Calculator
    const pkgSelect = document.getElementById('packageSelect');
    const guestsInput = document.getElementById('guestsInput');
    const totalDisplay = document.getElementById('totalPriceDisplay');
    const unitPriceDisplay = document.getElementById('unitPriceDisplay');

    function updatePrice() {
        if (!pkgSelect || !guestsInput || !totalDisplay) return;
        const selectedOption = pkgSelect.options[pkgSelect.selectedIndex];
        const price = parseFloat(selectedOption.getAttribute('data-price')) || 0;
        const guests = parseInt(guestsInput.value) || 1;
        const total = (price * guests).toFixed(2);
        if (unitPriceDisplay) unitPriceDisplay.textContent = `$${price.toFixed(2)}`;
        totalDisplay.textContent = `$${total}`;
    }

    if (pkgSelect && guestsInput) {
        pkgSelect.addEventListener('change', updatePrice);
        guestsInput.addEventListener('input', updatePrice);
        updatePrice();
    }

    // Admin Database Tab Switcher
    const tabBtns = document.querySelectorAll('.db-tab-btn');
    const tabPanels = document.querySelectorAll('.db-panel');

    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            tabBtns.forEach(b => b.classList.remove('active'));
            tabPanels.forEach(p => p.classList.remove('active'));
            btn.classList.add('active');
            const target = document.getElementById(btn.getAttribute('data-target'));
            if (target) target.classList.add('active');
        });
    });

    // Live Search Filter on Destinations / Packages
    const liveSearch = document.getElementById('liveSearchInput');
    if (liveSearch) {
        liveSearch.addEventListener('keyup', (e) => {
            const term = e.target.value.toLowerCase();
            document.querySelectorAll('.travel-card').forEach(card => {
                const text = card.textContent.toLowerCase();
                card.style.display = text.includes(term) ? 'flex' : 'none';
            });
        });
    }
});

/* ==========================================================================
   Malandula Enterprise — administrator dashboard interactions
   Sidebar navigation, Chart.js visualisations and quick keyboard shortcuts.
   ========================================================================== */
(function () {
    'use strict';

    var body = document.body;
    var overlay = document.querySelector('[data-sidebar-overlay]');
    var mobileQuery = window.matchMedia('(max-width: 991.98px)');

    function syncOverlay() {
        if (!overlay) return;
        var open = body.classList.contains('sidebar-open');
        overlay.hidden = !open;
    }

    function closeMobileSidebar() {
        body.classList.remove('sidebar-open');
        syncOverlay();
    }

    // Restore the desktop sidebar preference.
    try {
        if (!mobileQuery.matches && localStorage.getItem('malandula-sidebar-collapsed') === '1') {
            body.classList.add('sidebar-collapsed');
        }
    } catch (error) {
        /* Storage can be unavailable in private browsing; ignore. */
    }

    document.querySelectorAll('[data-sidebar-toggle]').forEach(function (button) {
        button.addEventListener('click', function () {
            if (mobileQuery.matches) {
                body.classList.toggle('sidebar-open');
                syncOverlay();
                return;
            }
            body.classList.toggle('sidebar-collapsed');
            try {
                localStorage.setItem(
                    'malandula-sidebar-collapsed',
                    body.classList.contains('sidebar-collapsed') ? '1' : '0'
                );
            } catch (error) {
                /* Ignore storage failures. */
            }
        });
    });

    if (overlay) {
        overlay.addEventListener('click', closeMobileSidebar);
    }

    mobileQuery.addEventListener('change', function (event) {
        if (!event.matches) closeMobileSidebar();
    });

    document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape') {
            closeMobileSidebar();
            return;
        }
        if (event.key !== '/' || event.ctrlKey || event.metaKey || event.altKey) return;
        var active = document.activeElement;
        if (active && ['INPUT', 'TEXTAREA', 'SELECT'].indexOf(active.tagName) !== -1) return;
        var search = document.querySelector('.admin-search input');
        if (search) {
            event.preventDefault();
            search.focus();
        }
    });

    /* --------------------------- Charts --------------------------- */

    var dataElement = document.getElementById('malandula-dashboard-data');
    if (!dataElement) return;

    var dashboardData;
    try {
        dashboardData = JSON.parse(dataElement.textContent);
    } catch (error) {
        return;
    }

    function formatMoney(value) {
        return Number(value || 0).toLocaleString('en-US', { maximumFractionDigits: 0 });
    }

    function markUnavailable(canvas) {
        var box = canvas.closest('.dash-chart-box');
        if (box) box.classList.add('chart-unavailable');
    }

    function chartFont() {
        return { family: 'Plus Jakarta Sans, Segoe UI, sans-serif', size: 11 };
    }

    Chart.defaults.font = chartFont();
    Chart.defaults.color = '#6F7B73';

    /* Sales line chart */
    var salesCanvas = document.getElementById('salesChart');
    var salesSelect = document.getElementById('salesRange');
    if (salesCanvas && window.Chart) {
        var points = function () {
            return (dashboardData.sales && dashboardData.sales[salesSelect.value]) || [];
        };
        var salesChart = new Chart(salesCanvas.getContext('2d'), {
            type: 'line',
            data: {
                labels: points().map(function (point) { return point.label; }),
                datasets: [{
                    label: 'Revenue (MK)',
                    data: points().map(function (point) { return point.value; }),
                    borderColor: '#168B50',
                    backgroundColor: 'rgba(22, 139, 80, 0.12)',
                    fill: true,
                    tension: 0.35,
                    borderWidth: 2,
                    pointRadius: 2,
                    pointHoverRadius: 5,
                    pointBackgroundColor: '#168B50',
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: { mode: 'index', intersect: false },
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: function (context) {
                                var point = points()[context.dataIndex] || { orders: 0 };
                                return ' MK ' + formatMoney(context.parsed.y) + ' · ' + point.orders + ' order(s)';
                            },
                        },
                    },
                },
                scales: {
                    x: { grid: { display: false }, ticks: { maxRotation: 0, autoSkip: true } },
                    y: {
                        beginAtZero: true,
                        ticks: { callback: function (value) { return formatMoney(value); } },
                    },
                },
            },
        });

        if (salesSelect) {
            salesSelect.addEventListener('change', function () {
                var current = points();
                salesChart.data.labels = current.map(function (point) { return point.label; });
                salesChart.data.datasets[0].data = current.map(function (point) { return point.value; });
                salesChart.update();
                document.querySelectorAll('[data-sales-total]').forEach(function (element) {
                    element.classList.toggle('is-current', element.dataset.salesTotal === salesSelect.value);
                });
            });
        }
    } else if (salesCanvas) {
        markUnavailable(salesCanvas);
    }

    /* Order status doughnut chart */
    var statusCanvas = document.getElementById('statusChart');
    var statusSelect = document.getElementById('statusRange');
    if (statusCanvas && window.Chart) {
        var statusValues = function () {
            return (dashboardData.status && dashboardData.status[statusSelect.value]) || {
                pending: 0, processing: 0, completed: 0, cancelled: 0,
            };
        };
        var values = statusValues();
        var statusChart = new Chart(statusCanvas.getContext('2d'), {
            type: 'doughnut',
            data: {
                labels: ['Pending', 'Processing', 'Completed', 'Cancelled'],
                datasets: [{
                    data: [values.pending, values.processing, values.completed, values.cancelled],
                    backgroundColor: ['#F5A900', '#3C8DFF', '#168B50', '#D85454'],
                    borderWidth: 0,
                    hoverOffset: 6,
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '68%',
                plugins: {
                    legend: { display: false },
                    tooltip: { callbacks: { label: function (context) { return ' ' + context.label + ': ' + context.parsed; } } },
                },
            },
        });

        if (statusSelect) {
            statusSelect.addEventListener('change', function () {
                var current = statusValues();
                statusChart.data.datasets[0].data = [
                    current.pending, current.processing, current.completed, current.cancelled,
                ];
                statusChart.update();
                document.querySelectorAll('[data-status-count]').forEach(function (element) {
                    element.textContent = current[element.dataset.statusCount] || 0;
                });
            });
        }
    } else if (statusCanvas) {
        markUnavailable(statusCanvas);
    }

    // Highlight the active range on load.
    document.querySelectorAll('[data-sales-total]').forEach(function (element) {
        element.classList.toggle('is-current', element.dataset.salesTotal === 'week');
    });
}());

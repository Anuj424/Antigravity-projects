document.addEventListener('DOMContentLoaded', () => {
    // --- Elements ---
    const loginForm = document.getElementById('login-form');
    const loginView = document.getElementById('login-view');
    const dashboardView = document.getElementById('dashboard-view');
    const logoutBtn = document.getElementById('logout-btn');
    const boardSelect = document.getElementById('board-select');
    const boardTitle = document.getElementById('board-title');
    const currentDate = document.getElementById('current-date');
    const emailInput = document.getElementById('email');
    const userNameDisplay = document.getElementById('user-name');

    // --- State ---
    let myCharts = [];

    // --- Date Initialization ---
    const options = { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' };
    currentDate.textContent = new Date().toLocaleDateString('en-US', options);

    // --- Theme config for charts ---
    Chart.defaults.color = '#94a3b8';
    Chart.defaults.font.family = "'Inter', sans-serif";
    const chartGridColor = 'rgba(255, 255, 255, 0.05)';

    // --- Login Logic ---
    loginForm.addEventListener('submit', (e) => {
        e.preventDefault();
        
        // Simple validation
        if(boardSelect.value && emailInput.value) {
            // Setup Dashboard Info based on login
            boardTitle.textContent = boardSelect.options[boardSelect.selectedIndex].text;
            userNameDisplay.textContent = emailInput.value.split('@')[0];
            
            // Toggle Views
            loginView.classList.remove('active');
            
            // Short timeout to create a smooth transition feel
            setTimeout(() => {
                dashboardView.classList.add('active');
                initCharts();
            }, 100);
        }
    });

    // --- Logout Logic ---
    logoutBtn.addEventListener('click', () => {
        dashboardView.classList.remove('active');
        
        // Destroy charts to prevent memory leaks or duplicate rendering on re-login
        myCharts.forEach(chart => chart.destroy());
        myCharts = [];
        
        setTimeout(() => {
            loginView.classList.add('active');
            loginForm.reset();
        }, 100);
    });

    // --- Charts Initialization ---
    function initCharts() {
        // 1. Consumption Area Chart (Line)
        const ctxConsumption = document.getElementById('consumptionChart').getContext('2d');
        const gradientConsumption = ctxConsumption.createLinearGradient(0, 0, 0, 300);
        gradientConsumption.addColorStop(0, 'rgba(14, 165, 233, 0.5)');
        gradientConsumption.addColorStop(1, 'rgba(14, 165, 233, 0.0)');

        const consumptionChart = new Chart(ctxConsumption, {
            type: 'line',
            data: {
                labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
                datasets: [{
                    label: 'Power Consumption (GWh)',
                    data: [35, 38, 40, 42, 48, 55, 60, 58, 45, 42, 38, 40],
                    borderColor: '#0ea5e9',
                    backgroundColor: gradientConsumption,
                    borderWidth: 3,
                    pointBackgroundColor: '#0f172a',
                    pointBorderColor: '#0ea5e9',
                    pointBorderWidth: 2,
                    pointRadius: 4,
                    fill: true,
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: 'rgba(15, 23, 42, 0.9)',
                        titleColor: '#fff',
                        bodyColor: '#fff',
                        padding: 12,
                        cornerRadius: 8,
                        borderColor: 'rgba(255,255,255,0.1)',
                        borderWidth: 1
                    }
                },
                scales: {
                    y: { grid: { color: chartGridColor, drawBorder: false } },
                    x: { grid: { display: false, drawBorder: false } }
                }
            }
        });

        // 2. Payment Status Chart (Doughnut)
        const ctxPayment = document.getElementById('paymentChart').getContext('2d');
        const paymentChart = new Chart(ctxPayment, {
            type: 'doughnut',
            data: {
                labels: ['Paid', 'Pending', 'Overdue'],
                datasets: [{
                    data: [75, 15, 10],
                    backgroundColor: ['#10b981', '#f59e0b', '#ef4444'],
                    borderWidth: 0,
                    hoverOffset: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '75%',
                plugins: {
                    legend: {
                        position: 'right',
                        labels: { padding: 20, usePointStyle: true, color: '#e2e8f0' }
                    }
                }
            }
        });

        // 3. Consumer Demographics (Bar)
        const ctxConsumer = document.getElementById('consumerChart').getContext('2d');
        const consumerChart = new Chart(ctxConsumer, {
            type: 'bar',
            data: {
                labels: ['Residential', 'Commercial', 'Industrial', 'Agricultural'],
                datasets: [{
                    label: 'Consumers (Thousands)',
                    data: [950, 200, 50, 120],
                    backgroundColor: '#8b5cf6',
                    borderRadius: 6,
                    borderSkipped: false,
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    y: { grid: { color: chartGridColor, drawBorder: false } },
                    x: { grid: { display: false, drawBorder: false } }
                }
            }
        });

        // 4. Revenue by Region (Radar or Polar Area)
        const ctxRevenue = document.getElementById('revenueChart').getContext('2d');
        const revenueChart = new Chart(ctxRevenue, {
            type: 'polarArea',
            data: {
                labels: ['North', 'South', 'East', 'West', 'Central'],
                datasets: [{
                    label: 'Revenue (M$)',
                    data: [3.5, 4.2, 2.1, 5.0, 1.8],
                    backgroundColor: [
                        'rgba(14, 165, 233, 0.7)',
                        'rgba(139, 92, 246, 0.7)',
                        'rgba(16, 185, 129, 0.7)',
                        'rgba(245, 158, 11, 0.7)',
                        'rgba(239, 68, 68, 0.7)'
                    ],
                    borderWidth: 1,
                    borderColor: '#0f172a'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    r: {
                        grid: { color: 'rgba(255, 255, 255, 0.1)' },
                        ticks: { display: false },
                        angleLines: { color: 'rgba(255, 255, 255, 0.1)' }
                    }
                },
                plugins: {
                    legend: {
                        position: 'right',
                        labels: { usePointStyle: true, color: '#e2e8f0' }
                    }
                }
            }
        });
        
        // Save references to destroy later
        myCharts.push(consumptionChart, paymentChart, consumerChart, revenueChart);
    }
});

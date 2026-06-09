// Các biến toàn cục
let salesChart = null;
let historicalDates = [];
let historicalSales = [];

document.addEventListener('DOMContentLoaded', () => {
    // Khởi tạo cơ chế điều hướng và chuyển đổi tab
    initNavigation();
    
    // Lấy dữ liệu lịch sử và khởi tạo biểu đồ
    fetchHistoryData();
    
    // Đăng ký sự kiện cho Form và ô Nhập liệu
    initFormHandlers();
});

/**
 * Xử lý chuyển đổi giữa giao diện Dashboard và giao diện Thông số mô hình.
 */
function initNavigation() {
    const dashboardLink = document.getElementById('menu-dashboard');
    const modelLink = document.getElementById('menu-model-details');
    
    const dashboardView = document.getElementById('dashboard-view');
    const modelView = document.getElementById('model-details-view');
    
    dashboardLink.addEventListener('click', (e) => {
        e.preventDefault();
        dashboardLink.classList.add('active');
        modelLink.classList.remove('active');
        
        dashboardView.classList.remove('hidden');
        modelView.classList.add('hidden');
    });
    
    modelLink.addEventListener('click', (e) => {
        e.preventDefault();
        modelLink.classList.add('active');
        dashboardLink.classList.remove('active');
        
        modelView.classList.remove('hidden');
        dashboardView.classList.add('hidden');
        
        // Điền các thông số mô hình (RMSE thực tế từ quá trình huấn luyện dữ liệu Kaggle)
        document.getElementById('train-rmse-val').innerText = '107.023,64 VNĐ';
        document.getElementById('test-rmse-val').innerText = '88.210,19 VNĐ';
    });
}

/**
 * Lấy lịch sử doanh số 30 ngày gần nhất từ backend và vẽ biểu đồ đường.
 */
async function fetchHistoryData() {
    try {
        const response = await fetch('/api/history');
        if (!response.ok) {
            throw new Error('Không thể lấy dữ liệu lịch sử');
        }
        
        const data = await response.json();
        historicalDates = data.dates;
        historicalSales = data.sales;
        
        // Cập nhật thẻ thống kê "Doanh thu hôm nay" với bản ghi cuối cùng
        if (historicalSales.length > 0) {
            const todaySales = historicalSales[historicalSales.length - 1];
            document.getElementById('today-sales-val').innerText = `${todaySales.toLocaleString('vi-VN', {maximumFractionDigits: 2})} VNĐ`;
            document.getElementById('ops-status-val').innerText = "ĐANG CHỜ AI...";
        }
        
        // Vẽ biểu đồ Chart.js
        renderChart(historicalDates, historicalSales);
        
    } catch (error) {
        console.error('Lỗi khi lấy dữ liệu lịch sử:', error);
        alert('Có lỗi xảy ra khi tải dữ liệu lịch sử từ máy chủ.');
    }
}

/**
 * Khởi tạo vẽ biểu đồ đường Chart.js.
 */
function renderChart(dates, sales) {
    const ctx = document.getElementById('salesChart').getContext('2d');
    
    // Tạo dải màu chuyển sắc (Gradients) để tạo phong cách trực quan cao cấp
    const blueGradient = ctx.createLinearGradient(0, 0, 0, 400);
    blueGradient.addColorStop(0, 'rgba(59, 130, 246, 0.4)');
    blueGradient.addColorStop(1, 'rgba(59, 130, 246, 0.0)');
    
    if (salesChart) {
        salesChart.destroy();
    }
    
    salesChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: dates,
            datasets: [{
                label: 'Doanh thu Thực tế',
                data: sales,
                borderColor: '#3b82f6',
                borderWidth: 3,
                backgroundColor: blueGradient,
                fill: true,
                tension: 0.35,
                pointBackgroundColor: '#3b82f6',
                pointBorderColor: '#0B0F19',
                pointBorderWidth: 2,
                pointRadius: 4,
                pointHoverRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false // Sử dụng chú thích (Legend) tùy chỉnh ở tiêu đề thẻ
                },
                tooltip: {
                    mode: 'index',
                    intersect: false,
                    backgroundColor: '#1E293B',
                    titleColor: '#F3F4F6',
                    bodyColor: '#D1D5DB',
                    borderColor: 'rgba(255, 255, 255, 0.08)',
                    borderWidth: 1,
                    padding: 10,
                    callbacks: {
                        label: function(context) {
                            return ` Doanh thu: ${context.raw.toLocaleString('vi-VN', {maximumFractionDigits: 2})} VNĐ`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: {
                        color: 'rgba(255, 255, 255, 0.03)',
                        borderColor: 'transparent'
                    },
                    ticks: {
                        color: '#9CA3AF',
                        font: {
                            family: 'Inter',
                            size: 10
                        },
                        maxTicksLimit: 10
                    }
                },
                y: {
                    grid: {
                        color: 'rgba(255, 255, 255, 0.05)',
                        borderColor: 'transparent'
                    },
                    ticks: {
                        color: '#9CA3AF',
                        font: {
                            family: 'Inter',
                            size: 11
                        },
                        callback: function(value) {
                            return value.toLocaleString('vi-VN') + ' VNĐ';
                        }
                    }
                }
            }
        }
    });
}

/**
 * Xử lý các sự kiện Form, các nút điền mẫu nhanh, tự động lấy dữ liệu và gọi API dự báo AI.
 */
function initFormHandlers() {
    const form = document.getElementById('prediction-form');
    const btnLoadLatest = document.getElementById('btn-load-latest');
    const presetButtons = document.querySelectorAll('.btn-preset');
    
    // Tự động điền dữ liệu sử dụng doanh số 7 ngày gần nhất trong CSV
    btnLoadLatest.addEventListener('click', () => {
        if (historicalSales.length < 7) {
            alert('Không đủ dữ liệu lịch sử (cần tối thiểu 7 ngày).');
            return;
        }
        
        // Lấy 7 giá trị cuối
        const last7 = historicalSales.slice(-7);
        for (let i = 0; i < 7; i++) {
            document.getElementById(`day-${i+1}`).value = last7[i].toFixed(2);
        }
    });
    
    // Các nút điền mẫu nhanh (Tăng trưởng, Giảm dần, Ổn định)
    presetButtons.forEach(button => {
        button.addEventListener('click', () => {
            const vals = button.getAttribute('data-vals').split(',');
            for (let i = 0; i < 7; i++) {
                document.getElementById(`day-${i+1}`).value = parseFloat(vals[i]).toFixed(2);
            }
        });
    });
    
    // Sự kiện gửi Form (Gọi API dự báo từ mô hình RNN)
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const submitBtn = document.getElementById('btn-predict');
        const originalBtnText = submitBtn.innerHTML;
        
        // Lấy các giá trị nhập vào từ các ô
        const sales_input = [];
        for (let i = 1; i <= 7; i++) {
            const val = parseFloat(document.getElementById(`day-${i}`).value);
            if (isNaN(val)) {
                alert(`Vui lòng nhập giá trị hợp lệ cho Ngày ${i}`);
                return;
            }
            sales_input.push(val);
        }
        
        try {
            // Thiết lập trạng thái đang tải (Loading)
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Đang xử lý bằng AI...';
            
            const response = await fetch('/api/predict', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ sales: sales_input })
            });
            
            const result = await response.json();
            
            if (!response.ok || !result.success) {
                throw new Error(result.error || 'Lỗi xử lý dự đoán');
            }
            
            // 1. Cập nhật các thẻ chỉ số thống kê
            const predictedValue = result.prediction;
            const pctChange = result.percent_change;
            
            document.getElementById('tomorrow-forecast-val').innerText = `${predictedValue.toLocaleString('vi-VN', {maximumFractionDigits: 2})} VNĐ`;
            
            // Định dạng kiểu mũi tên và màu sắc tăng/giảm
            const trendPctEl = document.getElementById('forecast-trend-pct');
            trendPctEl.className = 'stat-trend ' + result.trend_class;
            
            const isUp = pctChange >= 0;
            trendPctEl.innerHTML = `
                <i class="fa-solid ${isUp ? 'fa-arrow-trend-up' : 'fa-arrow-trend-down'}"></i>
                ${isUp ? '+' : ''}${pctChange}% so với hôm nay
            `;
            
            // 2. Cập nhật trạng thái vận hành siêu thị
            const opsStatusEl = document.getElementById('ops-status-val');
            opsStatusEl.innerText = result.trend_status;
            opsStatusEl.className = 'stat-value text-medium ' + (
                result.trend_class === 'trend-up' ? 'trend-up' : 
                result.trend_class === 'trend-down' ? 'trend-down' : 'trend-stable'
            );
            
            // 3. Hiển thị bảng khuyến nghị chiến lược từ AI
            const recPanel = document.getElementById('recommendation-result');
            const recText = document.getElementById('rec-text-content');
            const recBadge = document.getElementById('trend-badge-text');
            
            recText.innerText = result.recommendation;
            recBadge.innerText = result.trend_status;
            recBadge.className = 'trend-badge ' + result.trend_class;
            
            recPanel.classList.remove('hidden');
            
            // 4. Cập nhật biểu đồ Chart.js để nối thêm điểm dự báo mới
            updateChartWithPrediction(predictedValue);
            
        } catch (error) {
            console.error('Lỗi dự báo:', error);
            alert(error.message || 'Lỗi không xác định khi gọi API dự báo AI.');
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerHTML = originalBtnText;
        }
    });
}

/**
 * Nối thêm điểm doanh thu dự báo ngày mai vào biểu đồ để trực quan hóa.
 */
function updateChartWithPrediction(predictedValue) {
    if (!salesChart || historicalDates.length === 0) return;
    
    // Sao chép các mảng dữ liệu gốc để tránh thay đổi trực tiếp trạng thái
    const dates = [...historicalDates];
    const sales = [...historicalSales];
    
    // Thêm nhãn và giá trị dự báo ngày mai
    dates.push('Ngày mai (Dự báo)');
    sales.push(predictedValue);
    
    // Vẽ lại biểu đồ Chart.js có kèm điểm dự báo mới
    const ctx = document.getElementById('salesChart').getContext('2d');
    
    const blueGradient = ctx.createLinearGradient(0, 0, 0, 400);
    blueGradient.addColorStop(0, 'rgba(59, 130, 246, 0.4)');
    blueGradient.addColorStop(1, 'rgba(59, 130, 246, 0.0)');
    
    salesChart.destroy();
    
    // Khởi tạo tập dữ liệu: một đường cho lịch sử, một đường nét đứt nối với điểm dự báo
    salesChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: dates,
            datasets: [
                {
                    label: 'Lịch sử Thực tế',
                    data: sales.map((val, idx) => idx < sales.length - 1 ? val : null),
                    borderColor: '#3b82f6',
                    borderWidth: 3,
                    backgroundColor: blueGradient,
                    fill: true,
                    tension: 0.35,
                    pointBackgroundColor: '#3b82f6',
                    pointRadius: 4,
                },
                {
                    label: 'Dự báo AI',
                    // Đoạn thẳng nét đứt màu cam kết nối ngày cuối lịch sử với ngày dự báo
                    data: sales.map((val, idx) => idx >= sales.length - 2 ? val : null),
                    borderColor: '#f97316', // Màu cam cho đường dự báo
                    borderWidth: 3,
                    borderDash: [5, 5], // Đường nét đứt
                    fill: false,
                    tension: 0.0, // Đường nối thẳng
                    pointBackgroundColor: '#f97316',
                    pointBorderColor: '#0B0F19',
                    pointBorderWidth: 2,
                    pointRadius: 6,
                    pointHoverRadius: 8
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    mode: 'index',
                    intersect: false,
                    backgroundColor: '#1E293B',
                    titleColor: '#F3F4F6',
                    bodyColor: '#D1D5DB',
                    borderColor: 'rgba(255, 255, 255, 0.08)',
                    borderWidth: 1,
                    padding: 10,
                    callbacks: {
                        label: function(context) {
                            const val = context.raw;
                            if (val === null) return null;
                            const isPredictionDataset = context.datasetIndex === 1;
                            return `${isPredictionDataset ? ' AI Dự báo' : ' Thực tế'}: ${val.toLocaleString('vi-VN', {maximumFractionDigits: 2})} VNĐ`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(255, 255, 255, 0.03)', borderColor: 'transparent' },
                    ticks: {
                        color: '#9CA3AF',
                        font: { family: 'Inter', size: 10 },
                        maxTicksLimit: 11
                    }
                },
                y: {
                    grid: { color: 'rgba(255, 255, 255, 0.05)', borderColor: 'transparent' },
                    ticks: {
                        color: '#9CA3AF',
                        font: { family: 'Inter', size: 11 },
                        callback: function(value) { return value.toLocaleString('vi-VN') + ' VNĐ'; }
                    }
                }
            }
        }
    });
}

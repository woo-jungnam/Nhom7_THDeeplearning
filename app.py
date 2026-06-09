from flask import Flask, request, jsonify, render_template
import pandas as pd
import numpy as np
import os
import pickle
import sys
from keras.models import load_model

# Cấu hình stdout sử dụng UTF-8 để in tiếng Việt trên console Windows
if sys.version_info >= (3, 7):
    sys.stdout.reconfigure(encoding='utf-8')

app = Flask(__name__)

# Đường dẫn
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(PROJECT_DIR, "sales_rnn_model.h5")
SCALER_PATH = os.path.join(PROJECT_DIR, "scaler.pkl")
CSV_PATH = os.path.join(PROJECT_DIR, "data", "daily_sales.csv")

# Biến toàn cục cho mô hình và bộ chuẩn hóa
model = None
scaler = None

def init_model():
    global model, scaler
    if os.path.exists(MODEL_PATH) and os.path.exists(SCALER_PATH):
        try:
            model = load_model(MODEL_PATH)
            with open(SCALER_PATH, 'rb') as f:
                scaler = pickle.load(f)
            print("Đã tải mô hình và bộ chuẩn hóa thành công.")
        except Exception as e:
            print(f"Lỗi khi tải mô hình hoặc bộ chuẩn hóa: {e}")
    else:
        print("Mô hình hoặc bộ chuẩn hóa không tồn tại. Vui lòng chạy train.py trước.")

@app.route('/')
def index():
    # Trả về trang giao diện Dashboard chính
    return render_template('index.html')

@app.route('/api/history', methods=['GET'])
def get_history():
    """
    Lấy dữ liệu lịch sử bán hàng của 30 ngày gần nhất để vẽ biểu đồ Chart.js.
    """
    if not os.path.exists(CSV_PATH):
        return jsonify({'error': 'Dữ liệu bán hàng chưa được khởi tạo.'}), 404
        
    try:
        df = pd.read_csv(CSV_PATH)
        last_30 = df.tail(30)
        return jsonify({
            'dates': last_30['Date'].tolist(),
            'sales': last_30['Sales'].tolist()
        })
    except Exception as e:
        return jsonify({'error': f'Lỗi đọc lịch sử: {str(e)}'}), 500

@app.route('/api/predict', methods=['POST'])
def predict():
    """
    Dự báo doanh số ngày tiếp theo dựa trên chuỗi doanh số 7 ngày gần nhất.
    """
    global model, scaler
    
    # Tải lại mô hình nếu chưa được tải (ví dụ nếu vừa train xong sau khi app đã chạy)
    if model is None or scaler is None:
        init_model()
        if model is None or scaler is None:
            return jsonify({'error': 'Hệ thống AI chưa được cấu hình hoặc huấn luyện mô hình.'}), 500
            
    data = request.json
    if not data or 'sales' not in data:
        return jsonify({'error': 'Thiếu dữ liệu đầu vào.'}), 400
        
    try:
        sales_input = data['sales']
        if len(sales_input) != 7:
            return jsonify({'error': 'Vui lòng cung cấp đúng dữ liệu doanh số của 7 ngày gần nhất.'}), 400
            
        # Chuyển đổi dữ liệu đầu vào thành số thực
        sales_list = [float(x) for x in sales_input]
        
        # 1. Chuẩn hóa giá trị đầu vào
        # bộ chuẩn hóa scaler được khớp trên mảng 2D kích thước (N, 1)
        sales_array = np.array(sales_list).reshape(-1, 1)
        scaled_sales = scaler.transform(sales_array)
        
        # 2. Thay đổi kích thước mảng thành (1, 7, 1) tương thích với SimpleRNN
        rnn_input = scaled_sales.reshape(1, 7, 1)
        
        # 3. Chạy dự báo từ mô hình AI
        prediction_scaled = model.predict(rnn_input)
        
        # 4. Giải chuẩn hóa giá trị dự báo về đơn vị doanh thu gốc
        prediction_orig = scaler.inverse_transform(prediction_scaled)
        predicted_value = round(float(prediction_orig[0][0]), 2)
        
        # So sánh với doanh số ngày gần nhất (sales_list[-1]) để sinh lời khuyên kinh doanh tương ứng
        last_day_sales = sales_list[-1]
        percent_change = ((predicted_value - last_day_sales) / last_day_sales) * 100
        
        if percent_change > 5.0:
            trend_status = "TĂNG MẠNH"
            trend_class = "trend-up"
            recommendation = (
                f"Tổng doanh thu dự kiến tăng mạnh vào ngày mai ({percent_change:+.1f}%). "
                "AI khuyến nghị chuỗi siêu thị tăng cường dự trữ các sản phẩm bán chạy, "
                "bố trí thêm nhân viên tại quầy thanh toán và chạy các chương trình quảng cáo giờ vàng để thúc đẩy doanh thu!"
            )
        elif percent_change < -5.0:
            trend_status = "GIẢM NHẸ"
            trend_class = "trend-down"
            recommendation = (
                f"Tổng doanh thu ngày mai có xu hướng giảm nhẹ ({percent_change:.1f}%). "
                "Khuyên dùng: Siêu thị nên tập trung vào các chương trình kích cầu mua sắm chéo, "
                "gửi mã giảm giá tri ân khách hàng thành viên và tối ưu hóa chi phí vận hành kho trong ngắn hạn."
            )
        else:
            trend_status = "ỔN ĐỊNH"
            trend_class = "trend-stable"
            recommendation = (
                f"Dự báo doanh số chuỗi siêu thị ngày mai duy trì ở mức ổn định ({percent_change:+.1f}%). "
                "Vận hành: Tiếp tục duy trì kế hoạch nhập hàng và phân bổ ca làm việc của nhân viên như bình thường."
            )
            
        return jsonify({
            'success': True,
            'prediction': predicted_value,
            'percent_change': round(percent_change, 2),
            'trend_status': trend_status,
            'trend_class': trend_class,
            'recommendation': recommendation
        })
        
    except ValueError:
        return jsonify({'error': 'Dữ liệu nhập vào phải là số hợp lệ.'}), 400
    except Exception as e:
        return jsonify({'error': f'Lỗi dự báo AI: {str(e)}'}), 500

if __name__ == '__main__':
    init_model()
    # Chạy ứng dụng trên cổng 5000
    app.run(debug=True, port=5000)

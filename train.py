import pandas as pd
import numpy as np
import os
import pickle
import math
import sys
import matplotlib.pyplot as plt
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_squared_error
from keras.models import Sequential
from keras.layers import Dense, SimpleRNN

# Cấu hình stdout sử dụng UTF-8 để in tiếng Việt trên console Windows
if sys.version_info >= (3, 7):
    sys.stdout.reconfigure(encoding='utf-8')

# Cố định seed ngẫu nhiên để tái lặp lại kết quả huấn luyện
np.random.seed(42)

def get_train_test(csv_path, split_percent=0.8):
    """
    Đọc dữ liệu doanh số từ CSV, chuẩn hóa trong khoảng 0 đến 1, và chia thành tập train/test.
    Đồng thời lưu bộ chuẩn hóa scaler thành file.
    """
    # Đọc cột Sales (chỉ số cột là 1)
    df = pd.read_csv(csv_path, usecols=[1], engine='python')
    data = np.array(df.values.astype('float32'))
    
    # Chuẩn hóa dữ liệu về khoảng từ 0 đến 1
    scaler = MinMaxScaler(feature_range=(0, 1))
    data = scaler.fit_transform(data).flatten()
    
    # Lưu bộ chuẩn hóa để Flask sử dụng (được lưu trực tiếp trong thư mục dự án)
    project_dir = os.path.dirname(os.path.dirname(csv_path))
    scaler_path = os.path.join(project_dir, 'scaler.pkl')
    with open(scaler_path, 'wb') as f:
        pickle.dump(scaler, f)
    print(f"Bộ chuẩn hóa (Scaler) đã lưu tại: {scaler_path}")
    
    n = len(data)
    split = int(n * split_percent)
    train_data = data[range(split)]
    test_data = data[split:]
    return train_data, test_data, data, scaler

def get_XY(dat, time_steps):
    """
    Tạo tập dữ liệu mẫu bằng chiến lược cửa sổ trượt không gối lên nhau từ bài giảng thực hành.
    """
    y_ind = np.arange(time_steps, len(dat), time_steps)
    Y = dat[y_ind]
    
    row_x = len(Y)
    X = dat[range(time_steps * row_x)]
    X = np.reshape(X, (row_x, time_steps, 1))
    return X, Y

def create_RNN(hidden_units, dense_units, input_shape, activation):
    """
    Xây dựng mô hình mạng RNN đơn giản sử dụng Keras Sequential.
    """
    model = Sequential()
    model.add(SimpleRNN(hidden_units, input_shape=input_shape, activation=activation[0]))
    model.add(Dense(dense_units, activation=activation[1]))
    model.compile(optimizer='adam', loss='mean_squared_error')
    return model

def main():
    project_dir = r"d:\DuLieuSinhVien\BCTHDEEP\baocao2"
    csv_path = os.path.join(project_dir, "data", "daily_sales.csv")
    
    print(f"Bắt đầu huấn luyện mô hình RNN trên dữ liệu thực tế: {csv_path}")
    
    # Đọc và tiền xử lý dữ liệu
    train_data, test_data, all_data, scaler = get_train_test(csv_path, split_percent=0.8)
    
    # Thiết lập số bước thời gian là 7 ngày
    time_steps = 7
    
    trainX, trainY = get_XY(train_data, time_steps)
    testX, testY = get_XY(test_data, time_steps)
    
    print(f"Kích thước tập Train - X: {trainX.shape}, Y: {trainY.shape}")
    print(f"Kích thước tập Test - X: {testX.shape}, Y: {testY.shape}")
    
    # Khởi tạo và biên dịch mô hình RNN
    # Sử dụng 8 nút ẩn (units) để có cấu trúc mạng đơn giản nhưng hiệu quả
    # Hàm kích hoạt: tanh cho SimpleRNN, linear cho lớp Dense ngõ ra (bài toán hồi quy)
    model = create_RNN(
        hidden_units=8,
        dense_units=1,
        input_shape=(time_steps, 1),
        activation=['tanh', 'linear']
    )
    
    model.summary()
    
    # Huấn luyện mô hình
    print("Đang huấn luyện mô hình (50 epochs)...")
    history = model.fit(
        trainX, trainY,
        epochs=50,
        batch_size=8,
        validation_data=(testX, testY),
        verbose=1
    )
    
    # Thực hiện dự báo
    train_predict = model.predict(trainX)
    test_predict = model.predict(testX)
    
    # Giải chuẩn hóa dự báo và nhãn thực tế về đơn vị gốc (doanh thu gốc)
    train_predict_orig = scaler.inverse_transform(train_predict)
    test_predict_orig = scaler.inverse_transform(test_predict)
    
    trainY_orig = scaler.inverse_transform(trainY.reshape(-1, 1))
    testY_orig = scaler.inverse_transform(testY.reshape(-1, 1))
    
    # Tính toán độ lỗi RMSE
    train_rmse = math.sqrt(mean_squared_error(trainY_orig, train_predict_orig))
    test_rmse = math.sqrt(mean_squared_error(testY_orig, test_predict_orig))
    print(f"\nĐánh giá độ lỗi mô hình:")
    print(f"Train RMSE: {train_rmse:.2f}")
    print(f"Test RMSE: {test_rmse:.2f}")
    
    # Lưu mô hình đã huấn luyện
    model_path = os.path.join(project_dir, "sales_rnn_model.h5")
    model.save(model_path)
    print(f"Mô hình đã được lưu thành công tại: {model_path}")
    
    # Vẽ đồ thị kết quả và lưu vào thư mục static để hiển thị lên web
    img_dir = os.path.join(project_dir, "static", "img")
    os.makedirs(img_dir, exist_ok=True)
    
    plt.figure(figsize=(12, 6))
    plt.plot(testY_orig, label='Doanh thu thực tế', color='#3b82f6', linewidth=2)
    plt.plot(test_predict_orig, label='AI Dự báo', color='#f97316', linewidth=2, linestyle='--')
    plt.title('Đánh giá mô hình RNN: Doanh thu Thực tế vs Dự báo (Dữ liệu Kaggle)', fontsize=14, pad=15)
    plt.xlabel('Chỉ số Mẫu (Index)', fontsize=12)
    plt.ylabel('Doanh thu siêu thị (VNĐ)', fontsize=12)
    plt.legend(fontsize=11)
    plt.grid(True, linestyle=':', alpha=0.6)
    
    plot_path = os.path.join(img_dir, "prediction_plot.png")
    plt.savefig(plot_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"Đồ thị so sánh đã được lưu tại: {plot_path}")

if __name__ == "__main__":
    main()

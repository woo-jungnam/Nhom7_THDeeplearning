import pandas as pd
import os
import sys

# Cấu hình stdout sử dụng UTF-8 để in tiếng Việt trên console Windows
if sys.version_info >= (3, 7):
    sys.stdout.reconfigure(encoding='utf-8')

def process_kaggle_data():
    # Định nghĩa các đường dẫn
    input_path = r"d:\DuLieuSinhVien\BCTHDEEP\baocao2\data\train.csv"
    output_path = r"d:\DuLieuSinhVien\BCTHDEEP\baocao2\data\daily_sales.csv"
    
    print("Đang đọc file dữ liệu train.csv lớn từ Kaggle (121.8 MB)...")
    if not os.path.exists(input_path):
        print(f"Lỗi: Không tìm thấy file dữ liệu tại {input_path}")
        return
        
    # Chỉ đọc cột date và sales để tiết kiệm bộ nhớ RAM và tăng tốc xử lý
    df = pd.read_csv(input_path, usecols=['date', 'sales'])
    
    print(f"Đã đọc thành công {len(df):,} dòng dữ liệu.")
    
    # Chuyển đổi cột ngày sang kiểu dữ liệu datetime
    df['date'] = pd.to_datetime(df['date'])
    
    print("Đang thực hiện cộng gộp doanh thu theo ngày của toàn bộ siêu thị và sản phẩm...")
    # Cộng gộp doanh thu bán hàng theo ngày
    daily_sales = df.groupby('date')['sales'].sum().reset_index()
    
    # Sắp xếp ngày tháng theo thứ tự thời gian tăng dần
    daily_sales = daily_sales.sort_values('date')
    
    # Đổi tên cột cho khớp với định dạng yêu cầu
    daily_sales.columns = ['Date', 'Sales']
    
    # Định dạng cột Date về kiểu YYYY-MM-DD
    daily_sales['Date'] = daily_sales['Date'].dt.strftime('%Y-%m-%d')
    
    # Lưu dữ liệu doanh số sạch sau xử lý ra file CSV
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    daily_sales.to_csv(output_path, index=False)
    
    print(f"\nXử lý hoàn tất!")
    print(f"Dữ liệu thu gọn từ {len(df):,} dòng xuống còn {len(daily_sales):,} ngày.")
    print(f"Khoảng thời gian: {daily_sales['Date'].min()} đến {daily_sales['Date'].max()}")
    print(f"Dữ liệu đã được lưu thành công tại: {output_path}")

if __name__ == "__main__":
    process_kaggle_data()

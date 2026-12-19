# VLSM Calculator

Công cụ chia khối địa chỉ IPv4 theo VLSM, chạy trên trình duyệt.

## Chức năng chính

- Nhập khối mạng IPv4 và danh sách subnet ( tên, số host, LAN hay đường nối router ).
- Cộng dự phòng ( mặc định 20%, làm tròn lên ), chọn prefix nhỏ nhất đủ chứa, cấp liên tiếp từ đầu khối theo số địa chỉ cần giảm dần.
- Xuất bảng network, prefix, subnet mask, dải host, gateway, broadcast và các vùng còn trống; tải kết quả về file CSV.
- Tùy chọn cấp mỗi subnet một prefix IPv6 /64, ghi cả dạng đầy đủ và rút gọn.
- 18 bộ test có sẵn: bấm một test để điền dữ liệu mẫu, hoặc chạy cả 18 test để xem đạt hay không.

## Cách dùng

Cần Python 3.8 trở lên, không phải cài thêm thư viện.

```
git clone https://github.com/fortress07/vlsm-calculator.git
cd vlsm-calculator
python app.py
```

Trình duyệt sẽ tự mở trang công cụ; nếu không, mở địa chỉ in ra trong terminal. Bấm Ctrl+C trong terminal để tắt.

Trên Windows, nếu lệnh `python` không chạy thì dùng `py app.py`. Chạy 18 test ngay trong terminal: `python -m unittest bo_test -v`.

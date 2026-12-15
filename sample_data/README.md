# Thư mục Dữ liệu Mẫu Tùy chọn (`DATA_GV_DIR`)

Thư mục dữ liệu điểm sinh viên thực tế (`data_GV/`) được chủ đích **không đưa lên GitHub** nhằm bảo vệ dữ liệu cá nhân của sinh viên và giảng viên (Nghị định 13/2023/NĐ-CP).

- **Chế độ Nạp file Trực tiếp (Khuyên dùng — chạy 100% độc lập)**: Bạn có thể đăng nhập trên Web/Mobile (`http://localhost:4173`) và tải trực tiếp bất kỳ tệp `.xlsx` hoặc gói `.zip` hồ sơ môn học nào thông qua nút **Nạp file Excel / ZIP** hoặc **Trình phân tích Tự động (Auto-Detect / Zero-Template AI)** mà **không cần `data_GV`**.
- **Chế độ Demo 1-Click & Bộ kiểm thử Golden 4 môn (`CMP6086`, `CMP1048`, `COS120`, `COS321`)**: Nếu bạn có bộ dữ liệu `data_GV` cục bộ, hãy sao chép `.env.example` thành `.env` và đặt:
  ```env
  DATA_GV_HOST_DIR=../data_GV
  ```
  (hoặc truyền biến môi trường `DATA_GV_DIR=/duong/dan/toi/data_GV` khi chạy Pytest/Django tại chỗ).

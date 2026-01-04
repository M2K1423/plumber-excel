# Trích xuất thông tin CV từ PDF sang Excel

## Hướng dẫn sử dụng

### 1. Cài đặt thư viện

```bash
pip install -r requirements.txt
```

### 2. Chuẩn bị

- Tạo thư mục `cvs` trong thư mục này
- Đặt tất cả file PDF CV vào thư mục `cvs`

### 3. Chạy script

```bash
python extract_cv_to_excel.py
```

### 4. Kết quả

File Excel `danh_sach_ung_vien.xlsx` sẽ được tạo trong thư mục `cvs` với các cột:

- File: Tên file PDF
- Họ tên
- Số điện thoại
- Email
- Năm sinh
- Học vấn

## Lưu ý

- Script tự động tìm và trích xuất thông tin từ PDF
- Nếu một số thông tin không tìm thấy, ô sẽ để trống
- Có thể điều chỉnh các pattern tìm kiếm trong code nếu cần

## Tùy chỉnh

Trong file `extract_cv_to_excel.py`, bạn có thể:

- Thay đổi đường dẫn thư mục PDF (dòng 118)
- Thay đổi tên file Excel output (dòng 124)
- Điều chỉnh các pattern tìm kiếm cho phù hợp với format CV của bạn

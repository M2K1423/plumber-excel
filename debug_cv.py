import pdfplumber
import os

# Chọn 1 file PDF để test
pdf_file = r"d:\openCV\cvs\2025 - CV MAR - BUI PHAM PHUONG THANH.pdf"

if os.path.exists(pdf_file):
    print(f"Đang đọc file: {pdf_file}")
    print("=" * 80)
    
    with pdfplumber.open(pdf_file) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            text = page.extract_text()
            print(f"\n--- TRANG {i} ---")
            # In 50 dòng đầu tiên
            lines = text.split('\n')[:50]
            for line in lines:
                print(line)
    
    print("\n" + "=" * 80)
    print("Kiểm tra xem có tên tiếng Việt có dấu không trong 50 dòng đầu")
else:
    print(f"File không tồn tại: {pdf_file}")
    print("\nDanh sách file PDF trong thư mục:")
    for f in os.listdir(r"d:\openCV\cvs"):
        if f.endswith('.pdf'):
            print(f"  - {f}")

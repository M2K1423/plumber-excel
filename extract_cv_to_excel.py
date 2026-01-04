import pdfplumber
import pandas as pd
import re
import os
from pathlib import Path
from PIL import Image
import pytesseract

# Cấu hình pytesseract (nếu cài đặt ở vị trí khác, thay đổi path)
# pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

class CVExtractor:
    def __init__(self, pdf_folder):
        self.pdf_folder = pdf_folder
        self.data = []
    
    def clean_text(self, text):
        """Làm sạch text, loại bỏ ký tự không hợp lệ cho Excel"""
        if not text:
            return ""
        text = re.sub(r'[\x00-\x08\x0B-\x0C\x0E-\x1F\x7F-\x9F]', '', text)
        text = text.replace('\n', ' ').replace('\r', ' ').replace('\t', ' ')
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
        
    def extract_text_from_pdf(self, pdf_path):
        """Trích xuất text từ file PDF"""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                text = ""
                for page in pdf.pages:
                    text += page.extract_text() + "\n"
                return text
        except Exception as e:
            print(f"Lỗi khi đọc {pdf_path}: {e}")
            return ""
    
    def extract_text_from_image(self, image_path):
        """Trích xuất text từ file ảnh JPG/PNG bằng OCR"""
        try:
            image = Image.open(image_path)
            text = pytesseract.image_to_string(image, lang='vie+eng')
            return text
        except Exception as e:
            # Nếu không có Tesseract, chỉ cảnh báo một lần
            if not hasattr(self, '_ocr_warned'):
                print(f"\n⚠️ Tesseract OCR chưa cài đặt. File JPG/PNG sẽ chỉ lấy thông tin từ tên file.")
                print("Để OCR file ảnh, tải Tesseract tại: https://github.com/UB-Mannheim/tesseract/wiki")
                self._ocr_warned = True
            return ""
    
    def extract_email(self, text):
        """Tìm email trong text"""
        text_clean = re.sub(r'\s+', ' ', text)
        
        # Pattern email chuẩn
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text_clean)
        
        # Lọc email hợp lệ (loại bỏ những email lạ)
        valid_emails = []
        for email in emails:
            email_lower = email.lower()
            # Bỏ qua email có domain lạ hoặc không hợp lệ
            if '@' in email and '.' in email.split('@')[1]:
                domain = email.split('@')[1]
                # Chấp nhận các domain phổ biến
                if any(d in domain for d in ['.com', '.vn', '.net', '.org', '.edu', '.gov']):
                    valid_emails.append(email)
        
        if valid_emails:
            return valid_emails[0]
        
        # Pattern email bị cách
        email_pattern_broken = r'([A-Za-z0-9._%+-]+)\s*@\s*([A-Za-z0-9.-]+)\s*\.\s*([A-Za-z]{2,})'
        broken_emails = re.findall(email_pattern_broken, text)
        if broken_emails:
            return f"{broken_emails[0][0]}@{broken_emails[0][1]}.{broken_emails[0][2]}"
        
        return ""
    
    def extract_phone(self, text):
        """Tìm số điện thoại trong text"""
        # Loại bỏ khoảng trắng thừa
        text_clean = re.sub(r'\s+', ' ', text)
        
        # Pattern với từ khóa
        phone_with_keywords = re.search(
            r'(?:phone|tel|mobile|điện\s+thoại|sđt|liên\s+hệ)[\s:]*([+\d][\d\s\.\-\(\)]{8,})',
            text_clean, re.IGNORECASE
        )
        if phone_with_keywords:
            phone_str = phone_with_keywords.group(1)
            phone = re.sub(r'[^\d]', '', phone_str)
            if len(phone) == 10 and phone[0] == '0':
                return phone
            elif len(phone) == 11 and phone[:2] == '84':
                return '0' + phone[2:]
        
        # Patterns điện thoại phổ biến
        phone_patterns = [
            r'(?:\+84|84|0)[\s.\-]?\d{1,3}[\s.\-]?\d{3}[\s.\-]?\d{3,4}',
            r'\b0\d{9}\b',  # 0xxxxxxxxx
            r'\b84\d{9}\b',  # 84xxxxxxxxx
        ]
        
        for pattern in phone_patterns:
            phones = re.findall(pattern, text_clean)
            for phone_match in phones:
                phone = re.sub(r'[^\d]', '', phone_match)
                # Validate số điện thoại Việt Nam
                if len(phone) == 10 and phone[0] == '0':
                    # Đầu số hợp lệ: 03, 05, 07, 08, 09
                    if phone[1] in '3578':
                        return phone
                elif len(phone) == 11 and phone[:2] == '84':
                    phone_vn = '0' + phone[2:]
                    if phone_vn[1] in '3578':
                        return phone_vn
                elif len(phone) == 9:
                    phone_vn = '0' + phone
                    if phone_vn[1] in '3578':
                        return phone_vn
        
        # Fallback: tìm số 10 chữ số bắt đầu bằng 0
        all_numbers = re.findall(r'\b0\d{9}\b', text)
        for num in all_numbers:
            if num[1] in '3578':
                return num
        
        return ""
    
    def extract_birth_year(self, text):
        """Tìm năm sinh trong text"""
        # Tìm pattern rõ ràng với từ khóa
        explicit_patterns = [
            r'(?:năm\s+sinh|ngày\s+sinh|date\s+of\s+birth|birth\s+date|dob|born|sinh\s+năm)[\s:,\-–]*(?:\d{1,2}[/\-\.]\d{1,2}[/\-\.])?(\d{4})',
        ]
        for pattern in explicit_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                year = match if isinstance(match, str) else match[0]
                if year and 1960 <= int(year) <= 2010:
                    return year
        
        # Tìm ngày tháng năm đầy đủ
        date_patterns = [
            r'\b(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})\b',
        ]
        for pattern in date_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                day, month, year = match
                try:
                    if 1 <= int(day) <= 31 and 1 <= int(month) <= 12:
                        if 1960 <= int(year) <= 2010:
                            return year
                except:
                    continue
        
        # Tìm năm trong phần đầu CV (thường là thông tin cá nhân)
        year_pattern = r'\b(19[6-9]\d|200\d|2010)\b'
        years = re.findall(year_pattern, text)
        text_length = len(text)
        for year in years[:15]:  # Tăng số năm xét
            year_pos = text.find(year)
            # Năm sinh thường ở đầu CV (30% đầu)
            if year_pos < text_length * 0.3:
                return year
        
        # Nếu không tìm được, lấy năm hợp lý đầu tiên
        if years:
            for year in years:
                if 1985 <= int(year) <= 2005:  # Khoảng năm sinh phổ biến
                    return year
        
        return ""
    
    def extract_name(self, text, filename=""):
        """Tìm tên trong text"""
        lines = text.strip().split('\n')
        potential_names = []
        
        for i, line in enumerate(lines[:20]):  # Tăng từ 15 lên 20 dòng
            line = line.strip()
            if not line or len(line) < 3 or len(line) > 100:
                continue
            
            skip_patterns = [
                r'curriculum|vitae|resume|profile|^cv$|objective',
                r'personal\s+information|thông\s+tin\s+cá\s+nhân',
                r'education|học\s+vấn|experience|kinh\s+nghiệm',
                r'@|http|www|\d{9,}',
                r'email|phone|address|địa\s+chỉ|số\s+điện|mobile',
                r'^\d+$|^[A-Z]$',
                r'digital\s+marketing|mục\s+tiêu|career|skills',
                r'bachelor|master|cử\s+nhân|thạc\s+sĩ',
                r'position|vị\s+trí|chức\s+danh'
            ]
            if any(re.search(pattern, line, re.IGNORECASE) for pattern in skip_patterns):
                continue
            
            # Tên viết hoa toàn bộ
            if line.isupper() and re.match(r'^[A-ZÀ-Ỹ\s]+$', line):
                words = line.split()
                if 2 <= len(words) <= 6:
                    # Ưu tiên tên ở vị trí đầu
                    score = 15 if i < 5 else 10
                    potential_names.append((i, line.title(), score))
            
            # Tên viết hoa chữ cái đầu (Title Case)
            elif re.match(r'^[A-ZÀ-Ỹ][a-zà-ỹ]+(\s+[A-ZÀ-Ỹ][a-zà-ỹ]+)+$', line):
                words = line.split()
                if 2 <= len(words) <= 6:
                    score = 20 if i < 5 else 15
                    potential_names.append((i, line, score))
            
            # Tên trong pattern "Họ và tên: ..."
            name_with_label = re.search(r'(?:họ\s+và\s+tên|tên|name)[\s:]+([A-ZÀ-Ỹ][A-ZÀ-Ỹa-zà-ỹ\s]+)$', line, re.IGNORECASE)
            if name_with_label:
                name = name_with_label.group(1).strip()
                words = name.split()
                if 2 <= len(words) <= 6:
                    potential_names.append((i, name.title(), 25))
        
        if potential_names:
            potential_names.sort(key=lambda x: (-x[2], x[0]))
            return potential_names[0][1]
        
        # Fallback: lấy từ tên file
        if filename:
            # Pattern: CV - TÊN.pdf hoặc CV_TÊN.pdf
            name_from_file = re.search(r'[-–_]\s*([A-ZÀ-Ỹ][A-ZÀ-Ỹa-zà-ỹ\s]+)\.(?:pdf|jpg|jpeg|png)$', filename, re.IGNORECASE)
            if name_from_file:
                name = name_from_file.group(1).strip()
                # Loại bỏ prefix như "CV", "MAR", "KD", etc.
                name = re.sub(r'^(?:CV|MAR|KD|NVKD|KDTV|KTD|NVKD)\s*[-–_]\s*', '', name, flags=re.IGNORECASE)
                if len(name) > 5 and len(name) < 50:
                    return ' '.join(name.split()).title()
        
        return ""
    
    def extract_education(self, text):
        """Tìm tên trường đại học và năm tốt nghiệp"""
        school_keywords = [
            'đại học', 'university', 'college', 'cao đẳng', 'học viện'
        ]
        
        # Các tên trường phổ biến ở Việt Nam
        common_schools = [
            'tôn đức thắng', 'văn lang', 'bách khoa', 'kinh tế', 'khoa học tự nhiên',
            'hoa sen', 'rmit', 'fpt', 'hutech', 'huflit', 'uit', 'hcmus', 'hcmut',
            'ngoại thương', 'sư phạm', 'y dược', 'nông nghiệp', 'thăng long',
            'banking university', 'finance', 'thương mại'
        ]
        
        lines = text.split('\n')
        school_name = ""
        graduation_year = ""
        
        # Tìm section Education/Học vấn trước
        education_section_start = -1
        for i, line in enumerate(lines):
            line_lower = line.strip().lower()
            if re.match(r'^(education|học\s+vấn|training|đào\s+tạo)[\s:]*$', line_lower):
                education_section_start = i
                break
        
        for i, line in enumerate(lines):
            line_clean = line.strip()
            line_lower = line_clean.lower()
            
            # Bỏ qua các dòng quá ngắn hoặc quá dài
            if len(line_clean) < 10 or len(line_clean) > 120:
                continue
            
            # Skip các từ khóa không phải tên trường
            strong_skip_patterns = [
                r'kinh\s+nghiệm|experience|work\s+history',
                r'kỹ\s+năng|skills|abilities',
                r'mục\s+tiêu|objective|career\s+goal|summary',
                r'làm\s+việc|working|worked|assist|ensure',
                r'phối\s+hợp|team|collaboration',
                r'ứng\s+dụng|application|linh\s+hoạt',
                r'industry\s*:|sales|business\s+development|purchasing|merchandising',
                r'bằng\s+cấp\s+cao\s+nhất|highest\s+degree\s+level',
                r'write\s+video|content\s+production|briefs',
                r'hỗ\s+trợ\s+bán|tư\s+vấn\s+sản\s+phẩm|khách\s+hàng',
                r'thị\s+trường|market|ampuchia|cambodia',
                r'đồng\s+góp|phát\s+triển\s+của\s+doanh',
                r'chứng\s+chỉ|certificate|bằng\s+lái'
            ]
            
            if any(re.search(pattern, line_lower) for pattern in strong_skip_patterns):
                continue
            
            # Kiểm tra có từ khóa trường học
            has_school_keyword = any(keyword in line_lower for keyword in school_keywords)
            has_common_school = any(school in line_lower for school in common_schools)
            
            if has_school_keyword or has_common_school:
                # Ưu tiên dòng trong section Education
                in_education_section = (education_section_start >= 0 and i > education_section_start and i < education_section_start + 15)
                
                school_line = line_clean
                
                # Loại bỏ các prefix
                prefixes_to_remove = [
                    r'^\d{4}\s*[-–]\s*\d{4}[\s:]*',
                    r'^education\s*[:\-–]\s*',
                    r'^học\s+vấn\s*[:\-–]\s*',
                    r'bachelor\s*(?:of)?\s*[:\-–]\s*',
                    r'master\s*(?:of)?\s*[:\-–]\s*',
                    r'from\s+',
                    r'cử\s+nhân\s*[:\-–]\s*',
                    r'thạc\s+sĩ\s*[:\-–]\s*',
                    r'^[\-–•]\s*',
                ]
                for prefix in prefixes_to_remove:
                    school_line = re.sub(prefix, '', school_line, flags=re.IGNORECASE)
                
                # Lấy phần tên trường (trước năm và dấu phẩy)
                school_line = re.sub(r'\s*[\(\[]?\d{4}\s*[-–]\s*\d{4}[\)\]]?.*$', '', school_line)
                school_line = re.sub(r'\s*[\(\[]\d{4}[\)\]].*$', '', school_line)
                school_line = re.sub(r',.*$', '', school_line)  # Cắt sau dấu phẩy
                school_line = school_line.rstrip('.,;:–-').strip()
                
                # Kiểm tra tính hợp lệ của tên trường
                word_count = len(school_line.split())
                
                # Tên trường hợp lệ thường có 2-10 từ
                if word_count < 2 or word_count > 10:
                    continue
                
                # Phải chứa từ khóa trường học hoặc tên trường phổ biến
                if not (any(keyword in school_line.lower() for keyword in school_keywords) or 
                        any(school in school_line.lower() for school in common_schools)):
                    continue
                
                # Lưu tên trường
                school_name = school_line
                
                # Tìm năm tốt nghiệp trong context
                context = ' '.join(lines[max(0, i-1):i+5])
                
                # Pattern 1: 2020-2024, (2020-2024)
                year_range = re.search(r'(\d{4})\s*[-–]\s*(\d{4})', context)
                if year_range:
                    graduation_year = year_range.group(2)
                else:
                    # Pattern 2: (2024), [2024]
                    single_year = re.search(r'[\(\[](\d{4})[\)\]]', context)
                    if single_year:
                        graduation_year = single_year.group(1)
                    else:
                        # Pattern 3: - 2024, : 2024
                        year_with_sep = re.search(r'[-–:]\s*(\d{4})\b', context)
                        if year_with_sep:
                            year = year_with_sep.group(1)
                            if 2010 <= int(year) <= 2030:
                                graduation_year = year
                
                break
        
        # Trả về tuple (tên trường, năm tốt nghiệp)
        return (school_name, graduation_year)
    
    def extract_info_from_cv(self, cv_path):
        """Trích xuất toàn bộ thông tin từ một CV (PDF hoặc ảnh)"""
        file_ext = Path(cv_path).suffix.lower()
        if file_ext == '.pdf':
            text = self.extract_text_from_pdf(cv_path)
        elif file_ext in ['.jpg', '.jpeg', '.png']:
            text = self.extract_text_from_image(cv_path)
        else:
            return None
        if not text:
            return None
        filename = os.path.basename(cv_path)
        
        # Lấy thông tin trường và năm tốt nghiệp
        school_name, graduation_year = self.extract_education(text)
        
        info = {
            'Tên file': self.clean_text(filename),
            'Họ và tên': self.clean_text(self.extract_name(text, filename)),
            'Số điện thoại': self.clean_text(self.extract_phone(text)),
            'Địa chỉ email': self.clean_text(self.extract_email(text)),
            'Năm sinh': self.clean_text(self.extract_birth_year(text)),
            'Trường học': self.clean_text(school_name),
            'Năm tốt nghiệp': self.clean_text(graduation_year)
        }
        return info
    
    def process_all_cvs(self):
        """Xử lý tất cả các file PDF và JPG trong thư mục"""
        pdf_files = list(Path(self.pdf_folder).glob('*.pdf'))
        jpg_files = list(Path(self.pdf_folder).glob('*.jpg'))
        jpeg_files = list(Path(self.pdf_folder).glob('*.jpeg'))
        png_files = list(Path(self.pdf_folder).glob('*.png'))
        all_files = pdf_files + jpg_files + jpeg_files + png_files
        if not all_files:
            print(f"Không tìm thấy file PDF hoặc ảnh nào trong thư mục {self.pdf_folder}")
            return
        print(f"Tìm thấy {len(all_files)} file ({len(pdf_files)} PDF, {len(jpg_files + jpeg_files + png_files)} ảnh)")
        for i, cv_file in enumerate(all_files, 1):
            print(f"Xử lý {i}/{len(all_files)}: {cv_file.name}")
            info = self.extract_info_from_cv(str(cv_file))
            if info:
                self.data.append(info)
        print(f"Đã xử lý xong {len(self.data)} CV")
    
    def export_to_excel(self, output_file='cv_data.xlsx'):
        """Xuất dữ liệu ra file Excel"""
        if not self.data:
            print("Không có dữ liệu để xuất")
            return
        df = pd.DataFrame(self.data)
        output_path = os.path.join(self.pdf_folder, output_file)
        df.to_excel(output_path, index=False, engine='openpyxl')
        print(f"\nĐã xuất dữ liệu ra file: {output_path}")
        print(f"Tổng số CV đã xử lý: {len(self.data)}")
        return output_path


def main():
    pdf_folder = r"d:\openCV\cvs"
    if not os.path.exists(pdf_folder):
        print(f"Thư mục {pdf_folder} không tồn tại!")
        return
    extractor = CVExtractor(pdf_folder)
    extractor.process_all_cvs()
    extractor.export_to_excel('danh_sach_ung_vien.xlsx')


if __name__ == "__main__":
    main()

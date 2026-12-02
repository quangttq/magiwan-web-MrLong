# Magiwan – Website mới (Wireless World)

Website tĩnh của **Công ty TNHH A.D.A – Magiwan**, thiết kế lại theo *Magiwan Brand Guideline v1.0*, giữ nguyên **toàn bộ nội dung bài viết cũ** của www.magiwan.vn (350 bài viết, các trang, chuyên mục, hình ảnh) và **giữ nguyên slug URL cũ** để không mất SEO khi thay thế.

## Phong cách thiết kế
- Lai **tối – sáng**: trang chủ, hero, khối giải pháp dùng nền than chì với hiệu ứng cam phát sáng; trang bài viết/tin tức nền sáng để dễ đọc.
- Màu: Magiwan Orange `#EB7F2F` (dải `#F69132 → #E5712D`), Charcoal `#383B3E`, chữ cam trên nền trắng `#B8480A` (đạt WCAG AA).
- Font: Montserrat (tiêu đề) + Open Sans (nội dung), hỗ trợ đầy đủ tiếng Việt.
- Điều hướng theo nhóm đối tượng: Khách hàng – Đối tác – Nội bộ; tìm kiếm toàn site (Ctrl/⌘ + K); responsive mobile.

## Cấu trúc
```
assets/          CSS, JS, logo (bản ngang nền tối/sáng, biểu tượng, favicon)
scripts/fetch.py Tải nội dung WordPress (posts, pages, categories, media) + ảnh từ magiwan.vn
scripts/build.py Sinh toàn bộ website tĩnh vào thư mục public/
.github/workflows/pages.yml  GitHub Actions: fetch → build → xuất bản GitHub Pages
```

## Xuất bản tự động (GitHub Pages)
1. **Settings → Pages → Build and deployment → Source: GitHub Actions** (làm 1 lần).
2. Mỗi lần push lên `main`, workflow *Build & Deploy Magiwan* tải nội dung mới nhất từ magiwan.vn, dựng site và xuất bản.
- Chạy thủ công: **Actions → Build & Deploy Magiwan → Run workflow**.
- Địa chỉ site: `https://<tài-khoản>.github.io/magiwan-web/` (xem trong Settings → Pages).
- Lần đầu tải ~1.100 ảnh có thể mất 20–60 phút (website gốc có chống bot nên tải chậm có kiểm soát).

## Chạy trên máy
```bash
pip install requests beautifulsoup4 lxml
python scripts/fetch.py     # tải dữ liệu vào data/ và ảnh vào public/wp-content/
python scripts/build.py     # sinh site vào public/
python -m http.server -d public 8000   # xem tại http://localhost:8000
```

## Trang được sinh
| Loại | Đường dẫn |
|---|---|
| Trang chủ | `/` |
| Bài viết (giữ slug cũ) | `/<slug>/` |
| Chuyên mục (giữ cấu trúc WP, phân trang) | `/danh-muc/<cha>/<con>/`, `/page/2/`… |
| Giới thiệu, Dịch vụ, Tin tức, Liên hệ | `/gioi-thieu/`, `/dich-vu/`, `/tin-tuc/`, `/lien-he/` |
| URL trang cũ (tong-quan, san-pham, chi-nhanh-…) | tự chuyển hướng sang trang mới |
| SEO | `sitemap.xml`, `robots.txt`, `404.html` |

## Thay thế website magiwan.vn
1. Kiểm tra bản GitHub Pages.
2. Trỏ tên miền: **Settings → Pages → Custom domain** → `www.magiwan.vn`, tạo bản ghi DNS CNAME `www` → `<tài-khoản>.github.io`; bật **Enforce HTTPS**.
3. Hoặc tải artifact `public/` và đưa lên hosting hiện tại.

## Lưu ý / cần xác nhận
- Biểu mẫu MailChimp nhúng trong bài cũ đã được lược bỏ (không hoạt động trên site tĩnh).
- Phiên bản tiếng Anh (`/en/`) chưa được chuyển đổi.
- Thông tin pháp lý, hotline, email lấy theo website hiện tại — cần Ban lãnh đạo xác nhận còn hiệu lực.

# github-trending-daily

Mỗi sáng GitHub Actions lấy danh sách repo trên https://github.com/trending (mọi ngôn ngữ, Python, TypeScript, JavaScript và bảng cả tuần) rồi lưu vào `data/`.

- `data/latest.json`: bản mới nhất
- `data/YYYY/YYYY-MM-DD.json`: lưu trữ theo ngày
- `scripts/scrape_trending.py`: script lấy dữ liệu (chạy trong `.github/workflows/trending.yml`, 8:20 và 9:05 sáng giờ Việt Nam)
- `scripts/report.py`: tạo trang báo cáo tiếng Việt, đánh giá repo nào hợp với công việc ecommerce

Chạy tay: tab **Actions** → **Scrape GitHub Trending** → **Run workflow**.

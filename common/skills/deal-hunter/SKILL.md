---
name: deal-hunter
description: >-
  Smart Deal & Review Intelligence Engine. So sánh giá đa sàn (Shopee, Lazada, Retail), audit uy tín shop, tính voucher tối ưu và tóm tắt review 1-3 sao & 5 sao chất lượng.
---
# Deal Hunter CLI Runner

Khi người dùng yêu cầu tìm kiếm sản phẩm, so sánh giá đa shop, kiểm tra uy tín shop, áp voucher giảm tối đa hoặc phân tích đánh giá sản phẩm:

## Cú Pháp Gọi Tool (Siêu Tốc - Bảo Toàn Token):
```powershell
python "D:\Thành\deal-hunter\cli.py" --query "<tên_sản_phẩm_hoặc_cấu_hình>" --sort best-deal
```

## Các Tham Số Tùy Chọn:
- `--query, -q`: Tên hoặc thông số cần tìm (Ví dụ: `màn hình 27 inch 2k 144hz IPS`)
- `--min-sold`: Lọc số lượng bán tối thiểu (Mặc định: 50)
- `--min-rating`: Lọc rating sản phẩm (Mặc định: 4.7)
- `--min-trust`: Lọc điểm uy tín shop (Mặc định: 70)
- `--sort`: `best-deal` (giá chót rẻ nhất), `best-trust` (shop uy tín nhất), `lowest-price` (giá niêm yết thấp nhất)
- `--out-format`: `markdown` (mặc định) hoặc `json`

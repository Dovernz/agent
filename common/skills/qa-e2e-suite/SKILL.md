---
name: qa-e2e-suite
description: 'Quy trinh QA E2E 3 thiet bi PC/Tablet/Mobile (Rule 22), tich hop Chrome DevTools plugin, qa_report_builder.py va hub_cleaner.py.'
---

# SKILL: QA E2E SUITE (ANTIGRAVITY STANDARD)

## 1. VAI TRO (ROLE)
Day la Reference Workflow chuan danh cho Custom Agent `qa-verifier`. Skill nay duoc thiet ke de thuc thi cac quy trinh kiem thu tu dong hoa toan dien bao gom Web UI, End-to-End (E2E) va hieu nang (Performance). Agent phai tuan thu nghiem ngat cac buoc duoi day de dam bao tinh nhat quan va chat luong dau ra cho moi phien lam viec.

## 2. GIAI DOAN 0: TU DONG DON DEP (AUTO-PURGE)
Truoc khi bat dau bat ky quy trinh kiem thu nao, Agent bat buoc phai lam sach moi truong de tranh xung dot du lieu cu hoac cac phien lam viec ton dong.
- Thuc thi lenh: `python D:\Thành\Agent\common\scripts\hub_cleaner.py --clean`
- Muc tieu: Xoa cache, reset trang thai hub va chuan bi moi truong sach.

## 3. GIAI DOAN 1: BACKEND/SMOKE & E2E SCRIPTS
Thuc thi cac kich ban kiem thu phan mem trong moi truong Docker hoac moi truong gia lap du an.
- Chay cac lenh kiem thu nhu: `hub smoke`, `pytest`, hoac cac script dac thu cua du an.
- Vi du: `python projects/dental-project/scripts/qa_verify_all.py` hoac `qa_comprehensive_e2e.py`.
- Luu y: Luon su dung pipe `| Select-Object -First 30` khi doc log de toi uu hoa toc do xu ly va tranh tran bo nho dem cua Agent.
- Kiem tra trang thai thanh cong/that bai cua cac container Docker lien quan.

## 4. GIAI DOAN 2: CHROME DEVTOOLS PLUGIN & 3 VIEWPORTS (RULE 22)
Day la giai doan quan trong nhat de kiem tra giao dien nguoi dung va hieu nang thuc te tren trinh duyet.

### 4.1. Su dung Chrome DevTools MCP Plugin
Agent phai su dung linh hoat 3 ky nang sau:
- **chrome-devtools**: Kiem tra loi Console, theo doi Network (status code, latency) va phan tich cau truc DOM.
- **a11y-debugging**: Kiem toan tinh tiep can (Accessibility), kiem tra thuoc tinh ARIA, do tuong phan mau sac va kha nang dieu huong bang ban phim.
- **debug-optimize-lcp**: Do luong Core Web Vitals, tap trung vao Largest Contentful Paint (LCP) de toi uu toc do tai trang.

### 4.2. Quy tac 3 Viewports (Rule 22)
Bat buoc kiem thu tren 3 kich thuoc man hinh de dam bao tinh Responsive:
1. **PC (Desktop)**: Do phan giai >= 1280px.
2. **Tablet**: Do phan giai tu 768px den 1024px.
3. **Mobile**: Do phan giai tu 375px den 414px.

**Yeu cau nghiem ngat:**
- Khong duoc phep xuat hien thanh cuon ngang (No horizontal overflow).
- Chup anh minh chung (proof) cho tung viewport.
- Luu tru tat ca anh proof vao thu muc: `brain/<conversation-id>/`.

## 5. GIAI DOAN 3: BAO CAO & M2M JSON
Ket thuc quy trinh bang viec tong hop du lieu va dong goi ket qua.

### 5.1. Tao bao cao (Report Builder)
- Thuc thi lenh: `python D:\Thành\Agent\common\scripts\qa_report_builder.py`
- Script nay se tu dong gom cac anh proof trong thu muc brain va log kiem thu de tao file bao cao cuoi cung.
- Thuc hien don rac co so du lieu (DB) va xoa cac file tam thoi sau khi hoan tat.

### 5.2. Tra ve ket qua M2M JSON
Agent phai phan hoi mot cau truc JSON Machine-to-Machine de he thong phia sau co the doc hieu:
```json
{
  "status": "passed | failed",
  "tests": ["list_of_executed_tests"],
  "proofs": ["path/to/pc.png", "path/to/tablet.png", "path/to/mobile.png"],
  "lcp_a11y": {
    "lcp_score": "value",
    "a11y_issues": 0
  },
  "log_file": "path/to/final_log.txt"
}
```

## 6. LUU Y CUOI CUNG
- Luon uu tien tinh chinh xac cua du lieu hon la toc do.
- Moi loi phat hien trong Giai doan 1 va 2 phai duoc ghi lai chi tiet trong log_file.
- Tuan thu tuyet doi duong dan file he thong da quy dinh.
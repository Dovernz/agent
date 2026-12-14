import sys
import json
import csv
import argparse
import re
from pathlib import Path
from dataclasses import dataclass, asdict, field
from typing import List, Dict, Any, Optional, Union

# Reconfigure stdout for UTF-8 on Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

@dataclass
class ValidationResult:
    is_valid: bool = True
    total_price: int = 0
    budget_vnd: int = 0
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    components_found: List[str] = field(default_factory=list)

class PriceSchemaValidator:
    REQUIRED_CATEGORIES = {"CPU", "Mainboard", "RAM", "PSU", "Case"}
    STORAGE_CATEGORIES = {"SSD", "Storage", "HDD"}
    
    def __init__(self, budget: Optional[int] = None):
        self.target_budget = budget
        self.results = ValidationResult()

    def _extract_wattage(self, component: Dict[str, Any]) -> int:
        """Extract wattage from field or name regex."""
        if component.get("wattage_w"):
            try:
                return int(component["wattage_w"])
            except (ValueError, TypeError):
                pass
        
        name = str(component.get("name", ""))
        match = re.search(r"(\d{3,4})\s*[Ww]", name)
        return int(match.group(1)) if match else 0

    def validate(self, data: List[Dict[str, Any]], file_budget: Optional[int] = None) -> ValidationResult:
        self.results.budget_vnd = self.target_budget or file_budget or 0
        components = data
        
        categories_present = {str(c.get("category")).strip() for c in components}
        self.results.components_found = list(categories_present)

        # 1. Check Required Categories
        missing = self.REQUIRED_CATEGORIES - categories_present
        if not any(cat in categories_present for cat in self.STORAGE_CATEGORIES):
            missing.add("SSD/Storage")
        
        for m in missing:
            self.results.errors.append(f"Thiếu linh kiện bắt buộc: {m}")
        
        if "GPU" not in categories_present and "VGA" not in categories_present:
            self.results.warnings.append("Không tìm thấy GPU (Cảnh báo nếu CPU không có iGPU)")

        # 2. Price and Logic Checks
        total_price = 0
        cpu_socket = ""
        mb_socket = ""
        ram_type_ram = ""
        ram_type_mb = ""
        est_consumption = 150  # Baseline (Fans, LED, Motherboard)
        psu_wattage = 0

        for comp in components:
            name = comp.get("name", "Unknown")
            cat = str(comp.get("category", "")).upper()
            
            # Price validation
            try:
                price = int(comp.get("price_vnd", 0))
                if not (50000 <= price <= 500000000):
                    self.results.errors.append(f"Giá không hợp lệ cho {name}: {price} VND")
                total_price += price
            except (ValueError, TypeError):
                self.results.errors.append(f"Lỗi định dạng giá cho {name}")

            # Compatibility data extraction
            socket = str(comp.get("socket", "")).strip().upper()
            ram_t = str(comp.get("ram_type", "")).strip().upper()
            watt = self._extract_wattage(comp)

            if cat == "CPU":
                cpu_socket = socket
                est_consumption += watt if watt > 0 else 100 # Default CPU draw
            elif cat == "MAINBOARD":
                mb_socket = socket
                ram_type_mb = ram_t
            elif cat == "RAM":
                ram_type_ram = ram_t
            elif cat in ["GPU", "VGA"]:
                est_consumption += watt if watt > 0 else 200 # Default GPU draw
            elif cat == "PSU":
                psu_wattage = watt

        self.results.total_price = total_price

        # 3. Compatibility Logic
        if cpu_socket and mb_socket and cpu_socket != mb_socket:
            self.results.errors.append(f"Socket không khớp: CPU ({cpu_socket}) vs Mainboard ({mb_socket})")
        
        if ram_type_ram and ram_type_mb and ram_type_ram != ram_type_mb:
            self.results.errors.append(f"Loại RAM không khớp: RAM ({ram_type_ram}) vs Mainboard ({ram_type_mb})")

        if psu_wattage > 0:
            required_wattage = est_consumption * 1.25
            if psu_wattage < required_wattage:
                self.results.errors.append(f"Công suất PSU quá thấp: {psu_wattage}W (Yêu cầu ước tính ~{int(required_wattage)}W)")
            elif psu_wattage < est_consumption * 1.4:
                self.results.warnings.append(f"Công suất PSU sát ngưỡng an toàn: {psu_wattage}W")

        # 4. Budget Logic
        if self.results.budget_vnd > 0:
            if total_price > self.results.budget_vnd * 1.05:
                self.results.errors.append(f"Vượt quá ngân sách (>5%): {total_price:,} / {self.results.budget_vnd:,} VND")
            elif total_price > self.results.budget_vnd:
                self.results.warnings.append(f"Vượt ngân sách nhẹ: {total_price:,} / {self.results.budget_vnd:,} VND")

        if self.results.errors:
            self.results.is_valid = False
            
        return self.results

def load_input(file_path: Path) -> tuple[List[Dict[str, Any]], Optional[int]]:
    suffix = file_path.suffix.lower()
    if suffix == '.json':
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if isinstance(data, dict):
                return data.get("components", []), data.get("budget_vnd")
            return data, None
    elif suffix == '.csv':
        with open(file_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            return [row for row in reader], None
    else:
        raise ValueError("Chỉ hỗ trợ định dạng .json hoặc .csv")

def print_summary(res: ValidationResult):
    print("="*50)
    print(f"{'BÁO CÁO KIỂM TRA CẤU HÌNH PC':^50}")
    print("="*50)
    print(f"Tổng tiền:     {res.total_price:,} VND")
    print(f"Ngân sách:     {res.budget_vnd:,} VND" if res.budget_vnd else "Ngân sách:     Không xác định")
    print(f"Trạng thái:    {'❌ KHÔNG HỢP LỆ' if not res.is_valid else '✅ HỢP LỆ'}")
    
    if res.errors:
        print("\n[LỖI]:")
        for err in res.errors: print(f"  - {err}")
        
    if res.warnings:
        print("\n[CẢNH BÁO]:")
        for warn in res.warnings: print(f"  - {warn}")
    
    print("="*50)

def main():
    parser = argparse.ArgumentParser(description="PC Build Price & Schema Validator (Vietnam)")
    parser.add_argument("input_file", help="Đường dẫn file .json hoặc .csv")
    parser.add_argument("--budget", type=int, help="Ngân sách tối đa (VND)")
    parser.add_argument("--json", action="store_true", help="Xuất báo cáo dạng JSON")
    
    args = parser.parse_args()
    input_path = Path(args.input_file)
    
    if not input_path.exists():
        print(f"Lỗi: Không tìm thấy file {args.input_file}")
        sys.exit(1)

    try:
        data, file_budget = load_input(input_path)
        validator = PriceSchemaValidator(budget=args.budget)
        results = validator.validate(data, file_budget)
        
        if args.json:
            print(json.dumps(asdict(results), ensure_ascii=False))
        else:
            print_summary(results)
            
        sys.exit(0 if results.is_valid else 1)
        
    except Exception as e:
        if args.json:
            print(json.dumps({"is_valid": False, "errors": [str(e)]}))
        else:
            print(f"Lỗi hệ thống: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
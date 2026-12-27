import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import main  # noqa: E402


class NormalizeTest(unittest.TestCase):
    def test_fullwidth_phone(self):
        self.assertEqual(main.normalize_phone("０９０-１２３４-５６７８"),
                         "090-1234-5678")

    def test_international_phone(self):
        self.assertEqual(main.normalize_phone("+81-3-1234-5678"), "03-1234-5678")

    def test_postal(self):
        self.assertEqual(main.normalize_postal("〒1500001"), "150-0001")

    def test_company_key_ignores_corp_form(self):
        self.assertEqual(main.company_key("株式会社サンプル製作所"),
                         main.company_key("サンプル製作所（株）"))

    def test_email_lower(self):
        self.assertEqual(main.normalize_email("TARO@Example.co.jp"),
                         "taro@example.co.jp")


class ProcessTest(unittest.TestCase):
    ROWS = [
        {"company": "株式会社サンプル", "contact_name": "山田 太郎",
         "email": "TARO@example.co.jp", "phone": "09012345678",
         "postal_code": "1000001", "address": "東京都", "website": "",
         "industry": "製造"},
        {"company": "サンプル（株）", "contact_name": "山田太郎",
         "email": "taro@example.co.jp", "phone": "",
         "postal_code": "100-0001", "address": "", "website": "example.co.jp",
         "industry": ""},
        {"company": "有限会社あおぞら", "contact_name": "",
         "email": "", "phone": "03-1234-5678",
         "postal_code": "150-0001", "address": "", "website": "",
         "industry": "食品"},
    ]

    def test_dedup_and_merge(self):
        normalized, kept, duplicates = main.process(self.ROWS)
        self.assertEqual(len(kept), 2)
        self.assertEqual(len(duplicates), 1)
        # merged row keeps fields from both copies
        self.assertEqual(kept[0]["website"], "example.co.jp")
        self.assertEqual(kept[0]["industry"], "製造")

    def test_quality_report(self):
        normalized, kept, duplicates = main.process(self.ROWS)
        report = main.quality_report(normalized, kept, duplicates)
        self.assertEqual(report["input_rows"], 3)
        self.assertEqual(report["output_rows"], 2)
        self.assertAlmostEqual(report["duplicate_rate"], 1 / 3, places=3)


if __name__ == "__main__":
    unittest.main()

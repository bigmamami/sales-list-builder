# 営業リスト整形ツール / Sales List Builder

表記ゆれ・重複・欠損のある会社リストCSVを、正規化・名寄せ・重複除去して、使える営業リストと品質レポートに変換するデモです。Python標準ライブラリのみ、オフライン実行、APIキー不要。サンプルデータはすべて架空です。

A demo that turns a messy company-list CSV (inconsistent notation, duplicates, missing fields) into a clean sales list plus a quality report. Python standard library only, fully offline, no API keys. All sample data is fictional.

## 実行方法 / Usage

```bash
python3 main.py                                  # sample/ を処理して output/ へ
python3 main.py --input your.csv --output-dir out
python3 -m unittest discover -s tests -v         # テスト / tests
```

## 入力 / Input

CSV（UTF-8）で以下の列。列名はこの形式に合わせてください（カスタマイズで変更可）。

`company, contact_name, email, phone, postal_code, address, website, industry`

サンプル `sample/companies_dirty.csv`（22行、架空）には、全角数字、`+81` 形式、法人格の表記ゆれ（株式会社／（株））、重複行、欠損が含まれています。

## 出力 / Output

- `output/cleaned.csv` — 正規化・重複除去済みリスト（サンプルでは22行→16行）。重複行同士は欠損項目を補完して統合します。
- `output/duplicates_removed.csv` — 除去した重複行（確認用）。
- `output/quality_report.json` — 件数、重複率（サンプル27.3%）、項目別欠損率、形式不正（電話・郵便番号・メール）の件数、業種別件数。

## 正規化ルール / Normalization rules

- 全角→半角（NFKC）、空白の整理、メールは小文字化
- 電話番号：数字のみ抽出、`+81`→`0`、ハイフン付与（携帯・IP電話・固定電話）
- 郵便番号：`123-4567` 形式
- Webサイト：スキーム除去・小文字化
- 名寄せキー：メール／電話番号／法人格を除いた会社名＋郵便番号のいずれか一致で同一と判定

## カスタマイズ範囲 / Customization

- 列名・列の追加（担当者部署、売上規模、都道府県の自動抽出など）
- 名寄せ条件の調整（住所のあいまい一致、ドメイン一致など）
- Excel（.xlsx）入出力、Googleスプレッドシート連携
- 定期実行＋差分レポート（新規追加・変更行だけ通知）
- 業種・エリアでの絞り込み、配信停止リストとの突合

## 注意 / Notes

- 本デモは手元のCSVを整形するもので、Webスクレイピングは含みません。リストの入手元と利用許諾はご確認ください。
- This demo cleans a CSV you already have; it does not scrape the web. Please make sure you have the right to use your list.

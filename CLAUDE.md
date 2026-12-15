# parking-osm：給 Claude Code 的工作規則

單一 HTML 檔的停車場管理 SPA（OpenStreetMap 平面車位、合約、按期帳單、收款對帳、臨時泊車）。詳細背景、資料結構、程式地圖和未完成事項見 [`docs/交接.md`](docs/交接.md)；帳務規則見 [`docs/帳務規則.md`](docs/帳務規則.md)。

## 必守

- **回覆用繁體中文（台灣用語）。** 介面文字依地區設定（`REG`，香港預設用「按金」「轉數快」等香港用語）；程式註解用英文。
- **保持單一檔案、沒有建置步驟。** 所有 HTML、CSS、JS 都在 `parking-osm.html`；外部只載入 cdnjs 的 Leaflet 1.9.4 和 Google Fonts（Figtree、Noto Sans HK）。不要引入框架或打包工具。
- **中文字最小 14px。** CJK 內文 15–16px，行高約 1.6；不要用斜體或過窄的字距排中文。
- **改帳務或臨停邏輯之前，先把規則寫出來給用戶確認**（列出現況、問題、建議，用選項讓他揀），確認後才寫程式，並同步更新 `docs/帳務規則.md`。用戶明確說過「這個會直接影響後續全部的對帳跟修改刪除」。
- 帳務不變規則（詳見帳務規則）：
  - 合約每一日只收一次，以帳單覆蓋的日子判斷，不看期數。
  - 帳務紀錄不刪除，只作廢、沖正或撤銷，並記錄原因。
  - 已開帳單要改金額時，作廢原單再重開，已收的錢轉到新單。
  - 預收屬於租戶。
- 所有改動資料的操作都經 `commit(fn, msg, {label, fin})`；涉及金錢的設 `fin:true`（復原時會要求確認）。不要直接改 `S` 後再呼叫 `persist()`。
- 資料格式有改動時，在 `normalize()` 加遷移，令舊的 localStorage 資料能自動升級；不要令舊資料失效。

## 測試

```sh
cd tests
npm i                          # 本地 Leaflet（測試不連網）
pip install playwright && playwright install chromium   # 或設 CHROME=/path/to/chrome
python run_all.py              # 全部；或 python run_all.py test_parking.py
```

- 瀏覽器時鐘固定在 2026-12-14 10:00 UTC（`FIXED_TIME` 可改），示範資料和帳單日期因此每次一樣。
- 截圖輸出到 `tests/shots/`。改介面後要打開截圖親眼看。
- 改動後全部測試要通過；新功能要加測試，寫法參考 `test_lease_lifecycle.py`、`test_parking.py`：呼叫頁面上的全域函數打開對話框，再讀 localStorage 驗證。
- 主程式包在 `{ … }` 區塊內：`function` 宣告是全域的（測試可以呼叫），`const`／`let`（例如 `S`）不是，所以要從 localStorage 讀資料。

## 本機執行

Windows 雙擊 `start.bat`（`serve.ps1`，localhost:8000 起）。OSM 官方圖磚需要 Referer，`file://` 開啟時會自動改用其他底圖。

## Git

- 預設分支 `main`。commit 訊息用 Conventional Commits（`feat:`、`fix:`、`docs:` 等），英文祈使句摘要，內文寫「為什麼」。
- `.ps1`／`.bat` 必須保持 CRLF（由 `.gitattributes` 處理）。

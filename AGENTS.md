# 續作規則

工作只屬於 TAC-tech4/Autonomous-Multi-AI。維持 NT$0 上限、手機瀏覽器操作和雲端維護。

先讀 PROGRESS.md、RESEARCH.md、DECISIONS.md，確認 main HEAD 和驗收狀態。一般技術決策自主處理，付款、敏感授權、不可逆操作或正式發布先取得 Owner 同意。

`amai/models.py` 服務兩個開放權重模型，`worker.py` 決定任務流程，`store.py` 保存工作記憶及版本，`site.py` 約束生成格式及測試。私有狀態放在 Codespace 的 `.data/`。GitHub Actions 僅建置和驗證本儲存庫，公開 Pages 僅提供經核對的示範成果與證據。

保持只轉發 8765 且為 Private。模型輸出不得取得帳號憑證或執行 shell。新增執行能力前先設計網路與資源隔離，並驗證跨使用者邊界。新增候選模型先核對官方授權、資源與實際輸出。

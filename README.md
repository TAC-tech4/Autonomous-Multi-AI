# Autonomous Multi-AI Development Platform

手機優先的多模型開發工作台。第一次驗收範圍是靜態互動網頁，含自然語言需求、真實模型審議、產生 HTML/CSS、瀏覽器測試、錯誤修復、私有預覽和同專案改版。

- [公開驗收工作台](https://tac-tech4.github.io/Autonomous-Multi-AI/)
- [私有 Codespaces 管理頁](https://github.com/codespaces)
- [驗證紀錄](https://github.com/TAC-tech4/Autonomous-Multi-AI/actions)

開啟本儲存庫現有的 Codespace，再開 Ports 的私有 8765 連結。手機使用已登入的 GitHub 瀏覽器。模型在雲端 CPU 執行，無需模型帳號或 API Key。

工作資料在 Codespace 的 `.data/`，請保留該 Codespace。正式環境與其他專案不在這個發布流程內。

## 雲端維護

```sh
bash .devcontainer/prepare.sh
.venv/bin/python -m unittest discover -s tests
.venv/bin/python -m amai.server
.venv/bin/python tests/acceptance.py
```

第一次任務下載並驗證約 2.17 GB 模型。小型主機一次只處理一個任務。接受測試會真的跑模型，並把兩次執行的結果輸出到 `test-results/`。

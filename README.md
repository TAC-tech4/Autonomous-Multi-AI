# Autonomous Multi-AI Development Platform

手機優先的多模型開發工作台。第一次驗收範圍是靜態互動網頁，含自然語言需求、真實模型審議、產生 HTML/CSS、瀏覽器測試、錯誤修復、私有預覽和同專案改版。

- [公開驗收工作台](https://tac-tech4.github.io/Autonomous-Multi-AI/)
- [私有 Codespaces 管理頁](https://github.com/codespaces)
- [驗證紀錄](https://github.com/TAC-tech4/Autonomous-Multi-AI/actions)

手機可直接瀏覽公開驗收記錄與生成成果。新的輸入需由私有主機提供。兩次雲端模型驗收均在 Work 執行，Codespaces 私有部署尚待通過連線及服務監聽驗證。詳見 [PROGRESS.md](PROGRESS.md)。

工作資料在 Codespace 的 `.data/`，請保留該 Codespace。正式環境與其他專案不在這個發布流程內。

## 雲端維護

```sh
bash .devcontainer/prepare.sh
.venv/bin/python -m unittest discover -s tests
.venv/bin/python -m amai.server
.venv/bin/python tests/acceptance.py
```

第一次任務下載並驗證約 2.17 GB 模型。小型主機一次只處理一個任務。接受測試會真的跑模型，並把兩次執行的結果輸出到 `test-results/`。

# 技術研究

| 候選 | 判斷與來源 |
|---|---|
| GitHub Models | GitHub Models 於 2026-07-30 退役。舊推論 API 不能當新架構基礎。[官方文件](https://docs.github.com/en/github-models) |
| Copilot CLI | 官方支援 OAuth 與不同方案。自動化仍要有合法對應授權；避免在服務端保存 Owner 個人憑證。[官方文件](https://docs.github.com/en/copilot/how-tos/copilot-cli/set-up-copilot-cli/authenticate-copilot-cli) |
| Qwen 與 SmolLM2 | 兩個獨立模型家族，權重標明 Apache 2.0。以固定 revision 和 SHA-256 在一個雲端 CPU 工作區執行。[Qwen](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF) · [SmolLM2](https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct) · [量化檔](https://huggingface.co/bartowski/SmolLM2-1.7B-Instruct-GGUF) · [llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b6898) |
| Hugging Face Spaces | CPU Basic 標示無時費。官方目前指出建立有運算的 Docker/Gradio Space 需要付費方案。[官方文件](https://huggingface.co/docs/hub/spaces-overview) |
| Cloudflare Workers AI | 免費方案有每日 10,000 neurons，超過會停止，部分模型需付費。此帳號的工作區與部署授權未驗證。[官方文件](https://developers.cloudflare.com/workers-ai/platform/pricing/) |
| 手機端 Transformers.js | 可在瀏覽器運行開放模型，效能取決於手機硬體、瀏覽器與模型。雲端 CPU 路徑可避開手機下載模型的依賴。[官方文件](https://huggingface.co/docs/transformers.js/index) |
| GitHub Actions | 公開儲存庫標準執行器適合本專案驗證與發布。產品條款限制無關工作和當作 serverless app 通用後端的負載，故不用它承載使用者任務。[條款](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features) · [計費](https://docs.github.com/en/actions/concepts/billing-and-usage) |
| Codespaces | 個人 GitHub Free 每月 120 核時與 15 GB-month。私有連接埠以帳號驗證；工作區會閒置停止，保留期限到時可能刪除。[額度](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces) · [連接埠](https://docs.github.com/en/codespaces/developing-in-a-codespace/forwarding-ports-in-your-codespace) |
| LangGraph | 可為代理流程提供持久化執行。初版步驟數固定，需要明確地保存 SQLite 任務與 Git 父版本，可先用小型調度器。[官方文件](https://docs.langchain.com/oss/python/langgraph/durable-execution) |
| 雲端隔離 | 首版限制產物為可驗證 HTML/CSS。任意程式執行後續須採隔離環境、無網路、縮限能力與資源，並驗證多租戶防護。[Docker 文件](https://docs.docker.com/engine/containers/run/) |

# 首次端到端驗收

由 iPhone 尺寸及觸控模擬 Chromium 從工作台送出兩次需求。兩次推論皆在本次 Work 雲端執行環境進行。示範內容是虛構飛行社 FAQ，用來驗證實際生成及修復。

## 第一版

- 任務 ID：`dbbde1d0e1e746139d88375230e48c8b`
- 生成 Git commit：`2692de71310c68a225441efd5179c258bc8f50f4`
- 真實推論模型：Qwen2.5-Coder-1.5B-Instruct, SmolLM2-1.7B-Instruct
- 模型輸出 tokens：1807
- 初版測試失敗：The single h1 must have exactly the text 'Taipei Flight Club'; found [' Taipei Flight Club FAQ'].；Make each summary touch target at least 44px tall. Set display:list-item, min-height:44px, padding:12px and box-sizing:border-box.
- 通過畫面：[Chromium 截圖](web/evidence/dbbde1d0e1e746139d88375230e48c8b/retest2.png)
- 檢查結果：`{"exactHeading": true, "mobileWidth": 390, "details": 3, "keyboardHeadingCount": 1, "minimumContrast": 13.65, "minimumSummaryHeight": 68}`

## 改版

- 任務 ID：`86921c3042e94152a044c4352cf4025a`
- 生成 Git commit：`68ee4fff76b6d55b6d0e23a914dc015a92675dff`
- 真實推論模型：Qwen2.5-Coder-1.5B-Instruct, SmolLM2-1.7B-Instruct
- 模型輸出 tokens：1164
- 通過畫面：[Chromium 截圖](web/evidence/86921c3042e94152a044c4352cf4025a/test.png)
- 檢查結果：`{"exactHeading": true, "mobileWidth": 390, "details": 3, "keyboardHeadingCount": 1, "minimumContrast": 13.65, "minimumSummaryHeight": 68}`

兩次版本共用同一專案。改版保留三個 disclosure，聚會由 Saturday 改為 Wednesday。模型討論、研究 URL 與瀏覽器輸出保留於 [workspace.json](web/evidence/workspace.json)。

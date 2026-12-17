# 方向 18｜多模态 AI 语音 + 屏幕交互：异常边界测试用例集

在线页面：https://wulinjun007.github.io/sidebiz-18-multimodal-voice-test-cases/

Apple keynote / bento 风格重设计版：深色主视觉 + 分节叙事 + 数据可视化 + 滚动动效（尊重 `prefers-reduced-motion`），所有数字、模板与实测口径延续原文档。

- **用例生成器 + 覆盖矩阵**：场景（座舱 / 家居 / 手机）× 模态组合（语音 / 触屏 / 手势 / 视线）× 11 类异常，导出 CSV / JSON。纯前端，见 `app.js`、`cases-data.js`。
- **实测依据**：用 espeak-ng 合成的音频（没有真人声音）在 whisper.cpp、Vosk、Silero VAD / WebRTC VAD 上实测，脚本与结果在 `trials/`（t0–t4）；页面用三个反常识结果 + 听力图 + 数据表呈现。
- **GitHub 20 项目**：候选 30 个筛选 20 个，核验 Stars、许可、commit，加权评分、深色项目图解与试跑指令；排除 10 个的原因可展开查看。
- **全球坐标（13 条公开参照）**：NHTSA、ISO 15008、ETSI ES 202 076、WCAG 2.2、W3C Web Speech API、Apple HIG Siri、Google Conversation Design、Microsoft HAX、Whisper 论文、Gemini Live、OpenAI Realtime VAD 等，逐条标注对应用例与原文链接，见 `_global.py`。
- **方法与运营档案**：01 需求 / 产品方案、02 年薪推断、04 第一性原理 7 问、06 放大 100 倍、07 20 项风险、08 20+6 个思维模型、09 去 AI 味 5 轮记录、10 验证与证据口径。
- 示例导出：`samples/sample-car-cases.csv` / `.json`；模板：`samples/case-templates.json`；完整报告：`report.md`。

## 重跑

```bash
python3 trials/t0_synth.py          # 需要 espeak-ng、numpy、soundfile
python3 trials/t1_whisper.py        # 需要本机编译的 whisper.cpp 与 ggml-base 模型
python3 trials/t2_vosk.py           # 需要 vosk 与 small 模型
python3 trials/t3_vad.py            # 需要 onnxruntime、silero_vad.onnx、webrtcvad-wheels
python3 _gen_site.py                # 生成页面、图解、听力图与 report.md
python3 -m http.server 8918 & cd trials && npm install && node t4_tool.mjs && node shot18.mjs
```

模型文件、音频和 whisper.cpp 源码没有放进仓库。页面不加载外部字体或脚本，离线可打开。

## 说明

- 这是检查清单，不是行业标准，也不来自任何公司的内部规范；标「经验推断」的条目需要按项目验证。
- 合成音频只用来暴露失败形态，不代表真人或车上的识别率；中文合成可懂度低，中文结果只作参考。
- 价格是假设，阈值是建议值，年薪区间是推断。
- 3 张场景图为 AI 生成（无品牌）；证据图、仓库图解与页面可视化由脚本绘制。
- 全球参照只引用公开可访问的标准摘要、设计指南、论文与产品文档，链接核对日期 2026-12-17；不代表相关组织认可本站。
- 本仓库代码以 MIT 许可提供；引用的第三方项目各按其许可证。

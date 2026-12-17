# 方向 18｜多模态 AI 语音 + 屏幕交互：异常边界测试用例集

在线页面：https://wulinjun007.github.io/sidebiz-18-multimodal-voice-test-cases/

- 用例生成器 + 覆盖矩阵：场景（座舱 / 家居 / 手机）× 模态组合（语音 / 触屏 / 手势 / 视线）× 11 类异常，导出 CSV / JSON。纯前端，见 `app.js`、`cases-data.js`。
- 依据：用 espeak-ng 合成的音频（没有真人声音）在 whisper.cpp、Vosk、Silero VAD / WebRTC VAD 上实测，脚本与结果在 `trials/`（t0–t4）。
- 示例导出：`samples/sample-car-cases.csv` / `.json`；模板：`samples/case-templates.json`。
- 去 AI 味 5 轮记录：`iterations/ROUND_LOG.md`；完整报告：`report.md`。

## 重跑

```bash
python3 trials/t0_synth.py          # 需要 espeak-ng、numpy、soundfile
python3 trials/t1_whisper.py        # 需要本机编译的 whisper.cpp 与 ggml-base 模型
python3 trials/t2_vosk.py           # 需要 vosk 与 small 模型
python3 trials/t3_vad.py            # 需要 onnxruntime、silero_vad.onnx、webrtcvad-wheels
python3 _gen_site.py                # 生成页面
python3 -m http.server 8918 & node trials/t4_tool.mjs && node trials/shot18.mjs
```

模型文件、音频、node_modules 和 whisper.cpp 源码没有放进仓库。

## 说明

- 这是检查清单，不是行业标准，也不来自任何公司的内部规范；标「经验推断」的条目需要按项目验证。
- 合成音频只用来暴露失败形态，不代表真人或车上的识别率；中文合成可懂度低，中文结果只作参考。
- 价格是假设，阈值是建议值，年薪区间是推断。
- 3 张场景图为 AI 生成（无品牌）。
- 本仓库代码以 MIT 许可提供；引用的第三方项目各按其许可证。

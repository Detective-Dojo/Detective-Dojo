<a href="https://detective-dojo.github.io/?lang=zh">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/hero-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/hero-light.webp" />
    <img src="./assets/hero-light.webp" alt="Detective Dojo — 真实世界多模态推理基准" width="100%" />
  </picture>
</a>

<p align="center">
  <strong>静态基准测模型能不能看图；Detective Dojo 测多模态 Agent 能不能进终端破案。</strong>
</p>

<p align="center">
  <a href="https://detective-dojo.github.io/?lang=zh">官网主页</a> &nbsp;·&nbsp;
  <a href="https://detective-dojo.github.io/?lang=zh#cases">78 题可视化展柜</a> &nbsp;·&nbsp;
  <a href="https://detective-dojo.github.io/?lang=zh#practice">试玩第 00 题</a> &nbsp;·&nbsp;
  <a href="https://detective-dojo.github.io/watch/?lang=zh">先导片 V8</a> &nbsp;·&nbsp;
  <a href="https://detective-dojo.github.io/submit/?lang=zh">一键供题</a> &nbsp;·&nbsp;
  <a href="https://huggingface.co/Detective-Dojo">Hugging Face</a> &nbsp;·&nbsp;
  <a href="./README.md"><strong>English</strong></a>
</p>

---

**Detective Dojo** 是面向真实物理世界的多模态 Agent 推理基准，包含 **78 道实测案件**、**6 大题型**与 **5 类模态**（37 视频 · 24 图像 · 13 音频 · 3 3D/轨迹 · 1 图+音混合；56 离线纯推理 · 22 受审计联网侦查）。解题 Agent 运行在隔离的 **Harbor** Linux 沙箱中——自由编写 Python、FFmpeg、OpenCV、信号处理与几何代码分析原生线索，由两阶段独立裁判执行严格二值判分（`CLEAN PASS = 1`，`FAIL = 0`）。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/architecture-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/architecture-light.webp" />
    <img src="./assets/architecture-light.webp" alt="Detective Dojo 统一存储与 Harbor 评测架构" width="100%" />
  </picture>
</p>

## 通过 Agent Skill 一键供题

为 **Claude Code**、**Codex**、**Antigravity**、**Cursor** 或 **Gemini CLI** 安装一次跨端 Skill：

```sh
npx skills add Detective-Dojo/Detective-Dojo
```

随后直接对你的 Agent 说：

> *"使用 `detective-dojo` 检查 `./my_clues/`，自动清理 EXIF/GPS 隐私元数据、生成原生 Harbor 目录并提交 PR。"*

### 底层配套 CLI（`dojo`）

也可以直接运行零第三方依赖的执行引擎（Python 3.11+，Rust `uv_build` 毫秒级安装）：

```sh
uv tool install git+https://github.com/Detective-Dojo/Detective-Dojo

# 剥离 EXIF/GPS -> 生成 Harbor 目录 -> 严格校验 -> 拆包传 HF 社区库并开纯文本 GitHub PR
dojo new ./my_clues --scrub
dojo check ./tasks/<task-id> --strict-privacy
dojo submit ./tasks/<task-id>
```

## 基准概览（`78 题`）

前往 [**detective-dojo.github.io/?lang=zh#cases**](https://detective-dojo.github.io/?lang=zh#cases) 在线浏览全部 78 道脱敏案件（`#01`–`#78`）及完整时长音视频预览；完整社区投稿模板见 [`tasks/EXAMPLE-acoustic-watch-rate/`](tasks/EXAMPLE-acoustic-watch-rate/)。

| 题型 | 题量 | 主要模态 | 核心考察能力 |
| :--- | :---: | :--- | :--- |
| **文字与转写** (`transcription`) | 16 | 视频 · 音频 · 图像 | 遮挡、无声、低信噪比或画外音字词与语音还原 |
| **动作与时序** (`sequences`) | 16 | 视频 · 音频 | 遮挡条件下的多步物理状态与事件时序追踪 |
| **空间推理** (`spatial`) | 13 | 图像 · 3D `.glb` · 轨迹/IMU · 图+音 | 三维几何、地理定位、运动学与多传感器对齐 |
| **视觉复原** (`reconstruction`) | 13 | 图像 · 视频 *（含复原图交付）* | 光学展平、反卷积去模糊与残片视觉重建 |
| **物理测量** (`measurement`) | 11 | 音频 · 视频 · 图像 | 带严格容差的物理、声学与精密计时定量测量 |
| **目标识别** (`identification`) | 9 | 视频 · 音频 · 图像 | 无直接标签或静音条件下的跨模态目标识别 |

## 存储契约、来源标准与评测诚信

- **GitHub 零二进制大文件**：[`tasks/`](tasks/) 下的社区 PR 只提交纯文本（`task.toml`、`instruction.md`、`verifier.md`、`meta.json`、`inputs.lock.json`）。所有原始线索自动按单题拆包提交至公开 Hugging Face 仓库 [**`Detective-Dojo/community-media`**](https://huggingface.co/datasets/Detective-Dojo/community-media) 并以 SHA-256 锁定。
- **真实物理证据 + 本地私有验真包**：优先接收本人亲手实拍/实测的原创物理案件（`original_capture`），也接受有清晰开源许可、可回源核验且能考倒前沿模型的真实科研/馆藏实测档案（`real_archive`，单源限量），拒收 AI 生成/仿真合成素材与脆性 `p^N` 子题堆叠。`dojo scrub` 剥离 EXIF/GPS；`dojo vault --proof-files` 将答案与真实性自证本地密封（只提交 `private_bundle_sha256`，初审通过后私下交接）。
- **候选池与固定分母**：每题均内置防污染标记 `DETECTIVEDOJO-CANARY-DD78-DO-NOT-TRAIN`（单人并发最多 3 个 Open PR，Agent 起草默认先开 Draft）。官方 `DD78` 保持 78 题固定分母；初审通过的社区 PR 进入 Open `candidate` 候选池，经隔离 Harbor 盲测与正式发版（`v1.1+`）终审收录后计入署名与论文共创。

详细规范请参阅 [`TASK_DESIGN.md`](TASK_DESIGN.md) 与 [`CONTRIBUTING.md`](CONTRIBUTING.md)。

## 引用

```bibtex
@misc{detectivedojo2026,
  title  = {Detective Dojo: A Real-World Multimodal Reasoning Benchmark},
  author = {Detective Dojo Team},
  year   = {2026},
  url    = {https://detective-dojo.github.io/}
}
```

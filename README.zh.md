<div align="center">

<img src="assets/app_icon.png" width="96" alt="明日方舟公招本地AI助手 图标" />

# 明日方舟 公开招募 本地AI助手

[English](README.md) | [한국어](README.ko.md) | [日本語](README.ja.md) | **简体中文**

[![下载最新版](https://img.shields.io/github/v/release/MinkwanK/arknights-recruit-helper?label=Download%20Latest&color=18181B&style=for-the-badge)](https://github.com/MinkwanK/arknights-recruit-helper/releases/latest)
[![100% 离线](https://img.shields.io/badge/Local%20AI-100%25%20Offline-059669?style=for-the-badge)](#安全与隐私)
[![GitHub Actions 构建](https://img.shields.io/badge/Build-GitHub%20Actions-2563EB?style=for-the-badge)](https://github.com/MinkwanK/arknights-recruit-helper/actions)
[![MIT License](https://img.shields.io/badge/License-MIT-71717A?style=for-the-badge)](LICENSE)

专为 Windows 打造的 **100% 离线本地 AI 悬浮窗工具**：每 3 秒自动识别《明日方舟》公开招募标签，即时提示 **4★ / 5★ / 6★ 保底**、**公招限定干员** 与 **1★ 支援机械（3小时50分）** 组合。

<br />

<img src="docs/preview_cn.png" width="440" alt="明日方舟公招本地AI助手界面 (CN)" />

</div>

---

## 核心特性

- **四服四语完整支持 (`CN / KR / EN / JP`):**
  - 内置各服务器最新官方公招池数据（**国服 163名** · 韩服 149名 · 国际服 149名 · 日服 149名）。
  - 首次启动自动识别系统语言，随时可在顶部下拉框无缝切换。
- **5★ / 6★ 保底提示音与顶部横幅提醒:**
  - 检测到 **5★ 保底或 6★（高级资深干员）** 时自动发出提示音并高亮提醒，防止手滑刷新词条。
- **公招限定干员徽章:**
  - 组合中包含公招限定干员（`因陀罗`、`火神`、`艾丝黛尔`、`清流`）时自动标注 **`★ 公招限定`**。
- **全局快捷键 (`F8` / `F9`):**
  - `F8`: 开始/暂停实时识别 · `F9`: 游戏中一键隐藏/显示悬浮窗。
- **3秒低占用识别 & 设置自动记忆:**
  - 画面无变化时自动跳过 OCR，几乎不占 CPU。
  - 自动保存语言、4套主题（纸白浅色/琥珀暗金/战术橄榄/暖棕深色）、透明度、提示音开关、窗口位置与自定义框选区域。

## 快速开始（免安装）

1. 前往 **[GitHub Releases](https://github.com/MinkwanK/arknights-recruit-helper/releases/latest)** 下载最新 **`ArknightsRecruitHelper.exe`**。
2. 双击直接运行，无需安装 Python 或任何依赖。
3. 选择游戏窗口（或点击 **「框选区域」** 框住 5 个标签区域），再点击 **「▶ 开始实时识别 (3秒)」** 即可。

## 安全与隐私

- **100% 本地离线运行:** 内置 ONNX 离线 OCR 模型（支持中/英/日/韩），不联网、不上传任何画面或数据。
- **纯截屏识别:** 绝不读取或修改游戏内存及客户端文件，安全无风险。
- **开源透明构建:** 官方发布的 `.exe` 均由 **GitHub Actions** 直接从本仓库公开源码自动构建。

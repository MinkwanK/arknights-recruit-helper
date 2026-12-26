<div align="center">

<img src="assets/app_icon.png" width="96" alt="アークナイツ公開求人AIツール アイコン" />

# アークナイツ 公開求人 ローカルAIツール

[English](README.md) | [한국어](README.ko.md) | **日本語** | [简体中文](README.zh.md)

[![最新版ダウンロード](https://img.shields.io/github/v/release/MinkwanK/arknights-recruit-helper?label=Download%20Latest&color=18181B&style=for-the-badge)](https://github.com/MinkwanK/arknights-recruit-helper/releases/latest)
[![100% オフライン](https://img.shields.io/badge/Local%20AI-100%25%20Offline-059669?style=for-the-badge)](#セキュリティと安全性)
[![GitHub Actions ビルド](https://img.shields.io/badge/Build-GitHub%20Actions-2563EB?style=for-the-badge)](https://github.com/MinkwanK/arknights-recruit-helper/actions)
[![MIT License](https://img.shields.io/badge/License-MIT-71717A?style=for-the-badge)](LICENSE)

Windows上の**アークナイツ（Arknights）**画面を3秒ごとに自動キャプチャし、**100%オフラインのローカルAI OCR（`RapidOCR`）**で公開求人タグを読み取り、**★4・★5・★6確定**、**公開求人限定オペレーター**、**★1ロボット（3時間50分）**の組み合わせを即座に表示する常時最前面オーバーレイツールです。

<br />

<img src="docs/preview_jp.png" width="440" alt="アークナイツ公開求人ローカルAIツール画面 (JP)" />

</div>

---

## 主な機能

- **4サーバー・4言語対応 (`KR / EN / JP / CN`):**
  - 各サーバー公式の最新公開求人プールを搭載（`日本版 149名` · `韓国版 149名` · `グローバル版 149名` · `大陸版 163名`）。
  - 初回起動時にOS言語を自動判定し、画面上部からいつでも切り替え可能です。
- **★5・★6確定 通知音＆アラートバナー:**
  - **★5確定や★6（上級エリート）**を検出すると通知音とバナーでお知らせし、うっかりタグ更新してしまうミスを防ぎます。
- **公開求人限定オペレーター表示:**
  - 公開求人限定キャラ（`インドラ`、`ヴァルカン`、`エステル`、`セイリュウ`）が含まれる組み合わせに **`★ 求人限定`** バッジを表示します。
- **グローバルショートカット (`F8` / `F9`):**
  - `F8`: 監視開始/一時停止 · `F9`: オーバーレイの表示/非表示切替。
- **3秒省電力監視＆設定の自動保存:**
  - 画面変化がない時はOCRをスキップしてCPU負荷を抑えます。
  - 言語、4種のUIテーマ、透明度、通知音、ウィンドウ位置、指定範囲（ROI）を自動保存します。

## クイックスタート（インストール不要）

1. **[GitHub Releases](https://github.com/MinkwanK/arknights-recruit-helper/releases/latest)** から最新の **`ArknightsRecruitHelper.exe`** をダウンロードします。
2. ダブルクリックでそのまま起動します（Python等の環境構築不要）。
3. ゲームウィンドウを選択するか、**「範囲指定」**でタグ5個の領域をドラッグし、**「▶ リアルタイム監視開始 (3秒)」**をクリックします。

## セキュリティと安全性

- **完全オフライン動作:** ONNX OCRモデルを同梱しており、外部サーバーへの送信やインターネット接続は一切ありません。
- **純粋な画面キャプチャのみ:** ゲームのメモリやクライアントファイルには一切干渉しません。
- **透明な自動ビルド:** 配布EXEは公開ソースコードから **GitHub Actions** によって自動ビルドされています。

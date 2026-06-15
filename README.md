# XYON Mars

> 150秒のシネマティック宇宙映像 — XYON-Locket Mark1 火星輸送ミッション

地球の発射台から、軌道上ドッキング、火星到着までを一本の映像にまとめた架空の宇宙ミッション映像。Blender + Cycles で構築、NASA Blue Marble 8K + 実天体 HDRI を使用、150秒の連続シネマティック。

## 完成品
- **解像度**: 1920×1080 @ 24fps
- **長さ**: 150秒 (3600フレーム)
- **品質**: Cycles 40spp + OIDN denoising
- **音響**: NASA Apollo 11 実録音 + Suno AI オーケストラ (8キュー、-17.4 LUFS)
- **最終サイズ**: 109MB H.264+AAC

## ストーリー (10シーン)

| # | 時間 | シーン |
|---|---|---|
| 1 | 0–4.5s | 発射台ワイドショット |
| 2 | 4.5–12s | エンジン点火クローズアップ (First Man / Apollo風) |
| 3 | 12–38s | リフトオフ + 重力ターン + 大気圏突破 |
| 4 | 38–60s | 軌道上ドッキング (3モジュール集結) |
| 5 | 60–73s | TLI バーン (火星遷移軌道投入) |
| 6 | 73–100s | 深宇宙巡航 |
| 7 | 100–127s | 火星接近 |
| 8 | 127–138s | MOI 逆噴射 |
| 9 | 138–148s | 火星軌道 + 着陸脚展開 |
| 10 | 148–150s | タイトル "Beyond Earth, For Humanity." |

## XYON-Locket Mark1 仕様

| | |
|---|---|
| 全長 | 122m |
| 直径 | 9m |
| 推進方式 | メタン / LOX |
| 第1段エンジン | XYON RE-1 真空 × 6 |
| 第2段エンジン | XYON RE-1 真空 × 1 |
| 再利用方式 | 完全再利用 (100回以上目標) |
| 設計寿命 | 完全再利用型 |

## 技術構成

### 映像
- **Blender 5.1** / **Cycles** + Metal GPU + CPU ハイブリッド
- 40spp + OIDN denoising (ACCURATE prefilter)
- AgX Punchy トーンマップ
- 解像度 1920×1080

### マテリアル
- NASA Blue Marble 8K Earth テクスチャ
- NASA / USGS 8K Mars テクスチャ
- PolyHaven 実天体 HDRI (Milky Way含む)
- Raptor風ベルノズル (銅熱染め + 冷却管リッジ)
- ガルガンチュア級 Fresnel 大気リム発光

### アニメーション
- 重力ターン (delayed pitch-over) — 現実準拠
- ロケットの組立フェーズ切替 (procedural → STL モデル)
- カメラシェイク (推力比例)
- Falcon-9 風着陸脚展開

### ポストプロダクション
- ffmpeg fog glow bloom + lens streaks
- Teal-Orange グレーディング
- ビネット + フィルムグレイン
- Chromatic aberration (subtle)

### 音響
- **NASA Apollo 11**: 実際のヒューストン管制音声 + サターンV エンジン轟音 + 「contact light」着陸コール
- **Suno AI**: 8キュー、Interstellar/First Man 風オーケストラ
- 最終ミックス: -17.4 LUFS / -2.0 dBTP (放送基準)

## ファイル構成

```
xyon_mars/
├── xyon_mars.blend           # メインBlenderファイル (Git LFS)
├── xyon_enhance.py           # Cycles + Metal設定
├── xyon_materials.py         # PBRマテリアル定義
├── xyon_textured_planets.py  # NASA Earth/Mars 統合
├── xyon_rocket.py            # XYON-Locket Mark1 形状生成
├── xyon_engines.py           # RE-1 ベルノズル生成
├── xyon_anim.py              # 150秒アニメーションハンドラ
├── render_resume.sh          # 自動再開レンダースクリプト
├── make_movie.sh             # ffmpeg ポストFX (bloom + grade)
└── audio/
    ├── nasa/                 # Apollo 11音源 (DL済み)
    ├── suno/                 # Suno生成オーケストラ
    ├── sound_cues.json       # 音響タイムライン
    ├── download_nasa_audio.sh
    ├── mix_audio.sh          # 14トラック ffmpeg ミックス
    └── mux_video_audio.sh    # 映像 + 音声マージ
```

## ライセンス

CC BY 4.0 (コード) / 各ファイルのライセンスに準拠 (NASA音声・テクスチャは public domain)

## 作者

向井地奏 — Claude Code との対話で構築

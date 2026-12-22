# Mifjpn Ocean 1.4, Voxel Shatter & Smoke Physics — Bedrock Edition

![Bedrock](https://img.shields.io/badge/Bedrock_%26_Pocket-26.0%2B-0078D4?style=flat-square)
![Engine](https://img.shields.io/badge/min__engine__version-1.26.0-1f6feb?style=flat-square)
![Ocean](https://img.shields.io/badge/Shader_Ocean_Waves-Height_1.4_Gerstner_PBR-0284c7?style=flat-square)
![Shatter](https://img.shields.io/badge/Block_Physics-Micro_Voxel_Shatter_%2B_Smoke_%2B_Doors-ea580c?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-2ea043?style=flat-square)

Procedural **RenderDragon / Vibrant Visuals Ocean Waves (Height 1.4), Fine Micro-Voxel Block Shatter, Melon & Pumpkin Juice Splash, Buoyant Turbulent Smoke & Dynamic Door Hinge/Slam Acoustics (`Mifjpn-Physics-Bedrock.mcpack`)** engineered from scratch for **Minecraft Bedrock & Pocket Edition 26.0+** (`min_engine_version: 1.26.0`).

外部画像・外部音源・第三者コードを一切使用せず、Sodium や Iris なしで統合版シェーダー（Vibrant Visuals / Mifjpn-PT 系）上でそのまま動く **波高 1.4 スケールの海面うねり**、**細かいミニブロック状の破壊ステージ＆粉砕パーティクル**、**カボチャ・スイカの果汁スプラッシュ**、**上昇渦スモーク**、および **戸（ドア・トラップドア・ゲート）の動的陰影 PBR と開閉きしみ・反響効果音** を `NumPy` + `Pillow` + 標準 `wave` から自動合成するパック（MITライセンス）です。Mob の死体ラグドールおよびドロップ品の重力転がりは意図的に含めないクリーン構成になっています。

---

## Key Features / 技術仕様

* **Shader-Driven Ocean Swell Height 1.4 — Zero Sodium/Iris Dependency (`water/water.json` + 16-Frame 128×2048 Water PBR)**
  * Configures native Bedrock `minecraft:water_settings` (`depth: 1.4`, `shape: 1.4`, 16 wave octaves) alongside 16-frame smooth-blended Gerstner trochoidal wave normal/MER flipbooks (`water_still`, `water_flow`).
* **Fine 16×16 Micro-Voxel Block Fracture & Pulverizing Shatter Particles (`destroy_stage_0..9` + `minecraft:block_destruct`)**
  * Replaces coarse vanilla crack lines with a fine micro-block grid and bursts broken blocks into 56 bouncing micro-voxel fragments with ground collision and restitution (`0.36`).
* **Melon & Pumpkin Juice Splatter + Wet Crunch Audio**
  * High-gloss wet rind/flesh 128x PBR, crimson/amber juice droplet splash emitters (`mifjpn:melon_juice_burst`, `mifjpn:pumpkin_pulp_burst`, `breaking_item_terrain`), and synthesized wet pulp crunch audio.
* **Buoyant Curling Smoke & Dynamic Door Hinge/Frame Acoustics (`sounds/mifjpn_physics/*.wav`)**
  * Turbulent wind-curl smoke particles with ceiling collision, paired with 128x door hinge/coffer normal maps and stick-slip hinge creak / frame rebound slam waveforms for wooden & iron doors, trapdoors, and fence gates.
* **Clean Scope**: No mob corpse ragdolls and no dropped-item physics clutter.

---

## License

MIT License
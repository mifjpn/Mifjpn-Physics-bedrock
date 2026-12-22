from pathlib import Path
import numpy as np
from PIL import Image

from phys_solver import (
    fbm_periodic,
    height_to_normal_dx_wrap,
    save_mono_wav,
    save_pbr_triplet,
    write_json_nobom,
)

WAVE_HEIGHT_SCALE = 1.4


def build_ocean_waves_height_1_4(pack_root: Path, res: int = 128, frames: int = 16):
    write_json_nobom(pack_root / "water" / "water.json", {
        "format_version": "1.21.40",
        "minecraft:water_settings": {
            "description": {
                "identifier": "minecraft:default_water"
            },
            "particle_concentrations": {
                "cdom": 1.15,
                "chlorophyll": 0.65,
                "suspended_sediment": 0.25
            },
            "waves": {
                "enabled": True,
                "depth": WAVE_HEIGHT_SCALE,
                "mix": 0.42,
                "pull": 0.46,
                "shape": 1.40,
                "octave_count": 16,
                "starting_frequency": 0.055,
                "frequency_scaling": 1.38,
                "starting_speed": 1.40,
                "speed_scaling": 1.08,
                "sample_width": 0.85
            }
        }
    })

    blocks_dir = pack_root / "textures" / "blocks"
    vy, ux = np.meshgrid(
        np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32),
        np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32),
        indexing="ij"
    )

    wave_components = [
        (1.0,  1.0, 1.0, 0.36 * WAVE_HEIGHT_SCALE),
        (2.0, -1.0, 2.0, 0.24 * WAVE_HEIGHT_SCALE),
        (1.0,  3.0, 2.0, 0.16 * WAVE_HEIGHT_SCALE),
        (3.0, -2.0, 3.0, 0.11 * WAVE_HEIGHT_SCALE),
        (4.0,  3.0, 4.0, 0.07 * WAVE_HEIGHT_SCALE),
    ]

    for is_flow, stem, grey_stem in [
        (False, "water_still", "water_still_grey"),
        (True,  "water_flow",  "water_flow_grey"),
    ]:
        rgba_list, grey_list, norm_list, mer_list = [], [], [], []
        for f_idx in range(frames):
            t_ph = (2.0 * np.pi * f_idx) / frames
            flow_shift = (f_idx / frames) if is_flow else 0.0
            v_adv = (vy - flow_shift) % 1.0

            swell = np.zeros((res, res), dtype=np.float32)
            for kx, ky, wt, amp in wave_components:
                th = 2.0 * np.pi * (kx * ux + ky * v_adv) - wt * t_ph
                swell += amp * (0.65 * np.sin(th) + 0.35 * np.cos(th - 0.4 * np.sin(th)))

            capillary = fbm_periodic((ux + 0.12 * np.cos(t_ph)) % 1.0, (v_adv + 0.12 * np.sin(t_ph)) % 1.0, base_period=8, octaves=3, seed=503)
            h_field = 0.5 + swell * 0.42 + (capillary - 0.5) * 0.18 * WAVE_HEIGHT_SCALE
            crest_foam = np.clip((swell - 0.34 * WAVE_HEIGHT_SCALE) * 1.9 + (capillary - 0.5) * 0.25, 0.0, 1.0)

            deep_col = np.array([0.10, 0.38, 0.68], np.float32)
            crest_col = np.array([0.36, 0.78, 0.96], np.float32)
            foam_col = np.array([0.88, 0.96, 1.00], np.float32)

            w_t = np.clip(h_field, 0.0, 1.0)
            rgb = deep_col * (1.0 - w_t[..., None]) + crest_col * w_t[..., None]
            rgb = rgb * (1.0 - crest_foam[..., None] * 0.55) + foam_col * (crest_foam[..., None] * 0.55)

            lum = np.clip(0.62 + (w_t - 0.5) * 0.52 + crest_foam * 0.32, 0.0, 1.0)
            alpha_u8 = np.clip(np.rint(178.0 + crest_foam * 52.0), 0, 255).astype(np.uint8)

            rgba_list.append(np.concatenate([np.clip(np.rint(np.clip(rgb, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8), alpha_u8[..., None]], axis=-1))
            grey_u8 = np.clip(np.rint(lum * 255.0), 0, 255).astype(np.uint8)
            grey_list.append(np.stack([grey_u8, grey_u8, grey_u8, alpha_u8], axis=-1))

            norm_list.append(height_to_normal_dx_wrap(h_field, strength=4.2 * WAVE_HEIGHT_SCALE))
            r_u8 = np.clip(np.rint(8.0 + crest_foam * 56.0), 0, 255).astype(np.uint8)
            mer_list.append(np.stack([
                np.zeros((res, res), dtype=np.uint8),
                np.zeros((res, res), dtype=np.uint8),
                r_u8,
                np.full((res, res), 255, dtype=np.uint8)
            ], axis=-1))

        rgba_strip = np.concatenate(rgba_list, axis=0)
        grey_strip = np.concatenate(grey_list, axis=0)
        norm_strip = np.concatenate(norm_list, axis=0)
        mer_strip = np.concatenate(mer_list, axis=0)

        save_pbr_triplet(blocks_dir, stem, rgba_strip, norm_strip, mer_strip)
        save_pbr_triplet(blocks_dir, grey_stem, grey_strip, norm_strip, mer_strip)

    write_json_nobom(pack_root / "textures" / "flipbook_textures.json", [
        {
            "flipbook_texture": "textures/blocks/water_still",
            "atlas_tile": "still_water",
            "ticks_per_frame": 2,
            "blend_frames": True
        },
        {
            "flipbook_texture": "textures/blocks/water_still_grey",
            "atlas_tile": "still_water_grey",
            "ticks_per_frame": 2,
            "blend_frames": True
        },
        {
            "flipbook_texture": "textures/blocks/water_flow",
            "atlas_tile": "flowing_water",
            "ticks_per_frame": 1,
            "blend_frames": True
        },
        {
            "flipbook_texture": "textures/blocks/water_flow_grey",
            "atlas_tile": "flowing_water_grey",
            "ticks_per_frame": 1,
            "blend_frames": True
        }
    ])


def build_fine_voxel_fracture_stages_and_shatter_particles(pack_root: Path, res: int = 128):
    env_dir = pack_root / "textures" / "environment"
    env_dir.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(202604)
    gy, gx = np.meshgrid(np.arange(16, dtype=np.float32), np.arange(16, dtype=np.float32), indexing="ij")
    center_bias = np.sqrt(((gx - 7.5) / 8.0) ** 2 + ((gy - 7.5) / 8.0) ** 2) * 0.45
    cell_rank = center_bias + rng.random((16, 16), dtype=np.float32) * 0.65
    order_norm = np.argsort(np.argsort(cell_rank.ravel())).reshape(16, 16).astype(np.float32) / 255.0

    cell_px = res // 16
    rank_up = np.kron(order_norm, np.ones((cell_px, cell_px), dtype=np.float32))
    py, px = np.meshgrid(np.arange(res), np.arange(res), indexing="ij")
    lx, ly = px % cell_px, py % cell_px
    is_seam = (lx == 0) | (ly == 0) | (lx == cell_px - 1) | (ly == cell_px - 1)
    is_hi_bevel = (lx == 1) | (ly == 1)

    for stage in range(10):
        thresh = (stage + 1) / 10.4
        broken_cell = rank_up < thresh
        near_crack = (rank_up < (thresh + 0.14)) & is_seam

        alpha = np.where(broken_cell, np.where(is_seam, 215, np.where(is_hi_bevel, 115, 165)), np.where(near_crack, 190, 0)).astype(np.uint8)
        shade = np.where(broken_cell & is_hi_bevel, 88, np.where(broken_cell & (~is_seam), 34, 14)).astype(np.uint8)
        stage_rgba = np.stack([shade, shade, shade, alpha], axis=-1)
        Image.fromarray(stage_rgba).save(env_dir / f"destroy_stage_{stage}.png", format="PNG", compress_level=5)

    part_tex_dir = pack_root / "textures" / "particle"
    part_tex_dir.mkdir(parents=True, exist_ok=True)
    atlas = np.zeros((128, 128, 4), dtype=np.uint8)

    qy, qx = np.meshgrid(np.linspace(-1.0, 1.0, 64, dtype=np.float32), np.linspace(-1.0, 1.0, 64, dtype=np.float32), indexing="ij")
    qr = np.sqrt(qx * qx + qy * qy)
    qn = fbm_periodic((qx + 1.0) * 0.5, (qy + 1.0) * 0.5, base_period=4, octaves=3, seed=613)

    sm_a = np.power(np.clip(1.0 - (qr + (qn - 0.5) * 0.38) / 0.92, 0.0, 1.0), 1.35)
    sm_l = np.clip(0.70 + 0.30 * (1.0 - qy * 0.4) * qn, 0.0, 1.0)
    atlas[0:64, 0:64, :3] = np.clip(np.rint(sm_l[..., None] * 255.0), 0, 255).astype(np.uint8)
    atlas[0:64, 0:64, 3] = np.clip(np.rint(sm_a * 235.0), 0, 255).astype(np.uint8)

    qang = np.arctan2(qy, qx)
    splat = qr + 0.18 * np.cos(qang * 5.0 + qn * 3.0)
    mel_in = splat <= 0.78
    mel_spec = ((qx + 0.22) ** 2 + (qy + 0.24) ** 2) <= 0.045
    mel_rgb = np.where(mel_spec[..., None], np.array([1.0, 0.92, 0.94], np.float32), np.array([0.92, 0.18, 0.26], np.float32) * (0.78 + 0.32 * (1.0 - qr)[..., None]))
    atlas[0:64, 64:128, :3] = np.clip(np.rint(np.clip(mel_rgb, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8)
    atlas[0:64, 64:128, 3] = np.where(mel_in, 238, 0).astype(np.uint8)

    pmp_splat = qr + 0.20 * np.sin(qang * 6.0 + qn * 3.5)
    pmp_in = pmp_splat <= 0.80
    pmp_spec = ((qx + 0.20) ** 2 + (qy + 0.22) ** 2) <= 0.045
    pmp_rgb = np.where(pmp_spec[..., None], np.array([1.0, 0.96, 0.82], np.float32), np.array([0.96, 0.54, 0.12], np.float32) * (0.76 + 0.34 * (1.0 - qr)[..., None]))
    atlas[64:128, 0:64, :3] = np.clip(np.rint(np.clip(pmp_rgb, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8)
    atlas[64:128, 0:64, 3] = np.where(pmp_in, 240, 0).astype(np.uint8)

    in_top = (np.abs(qx) + np.abs(qy + 0.24) * 1.8) <= 0.62
    in_left = (qx >= -0.62) & (qx <= 0.0) & (qy >= -0.24) & (qy <= 0.56) & ((qy - (-0.24)) >= (-qx * 0.45 - 0.1))
    in_right = (qx > 0.0) & (qx <= 0.62) & (qy >= -0.24) & (qy <= 0.56) & ((qy - (-0.24)) >= (qx * 0.45 - 0.1))
    cube_m = in_top | in_left | in_right
    cube_l = np.where(in_top, 0.96, np.where(in_left, 0.74, 0.54))
    atlas[64:128, 64:128, :3] = np.clip(np.rint(cube_l[..., None] * 255.0), 0, 255).astype(np.uint8)
    atlas[64:128, 64:128, 3] = np.where(cube_m, 255, 0).astype(np.uint8)

    Image.fromarray(atlas).save(part_tex_dir / "mifjpn_physics_fx.png", format="PNG", compress_level=5)

    p_dir = pack_root / "particles"

    write_json_nobom(p_dir / "block_destruct.particle.json", {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {
                "identifier": "minecraft:block_destruct",
                "basic_render_parameters": {
                    "material": "particles_alpha",
                    "texture": "atlas.terrain"
                }
            },
            "components": {
                "minecraft:emitter_rate_instant": {
                    "num_particles": 56
                },
                "minecraft:emitter_lifetime_once": {
                    "active_time": 0.15
                },
                "minecraft:emitter_shape_box": {
                    "half_dimensions": [0.46, 0.46, 0.46],
                    "direction": "outwards"
                },
                "minecraft:particle_lifetime_expression": {
                    "max_lifetime": "math.random(0.65, 1.45)"
                },
                "minecraft:particle_initial_speed": "math.random(1.8, 4.6)",
                "minecraft:particle_initial_spin": {
                    "rotation": "math.random(0, 360)",
                    "rotation_rate": "math.random(-320, 320)"
                },
                "minecraft:particle_motion_dynamic": {
                    "linear_acceleration": [0.0, -13.5, 0.0],
                    "linear_drag_coefficient": 1.25
                },
                "minecraft:particle_motion_collision": {
                    "collision_drag": 4.5,
                    "coefficient_of_restitution": 0.36,
                    "collision_radius": 0.05
                },
                "minecraft:particle_appearance_billboard": {
                    "size": [
                        "0.075 * (1.0 - 0.45 * (variable.particle_age / variable.particle_lifetime))",
                        "0.075 * (1.0 - 0.45 * (variable.particle_age / variable.particle_lifetime))"
                    ],
                    "facing_camera_mode": "rotate_xyz",
                    "uv": {
                        "texture_width": 1,
                        "texture_height": 1,
                        "uv": ["variable.particle_random_1 * 0.015", "variable.particle_random_2 * 0.015"],
                        "uv_size": [0.008, 0.008]
                    }
                },
                "minecraft:particle_appearance_lighting": {}
            }
        }
    })

    for fname, pid, life_lo, life_hi, sz_base, up_acc in [
        ("basic_smoke.particle.json",         "minecraft:basic_smoke_particle",         1.4, 2.8, 0.16, 1.85),
        ("campfire_smoke.particle.json",      "minecraft:campfire_smoke_particle",      3.2, 5.4, 0.38, 1.35),
        ("campfire_tall_smoke.particle.json", "minecraft:campfire_tall_smoke_particle", 5.5, 8.5, 0.44, 1.55),
    ]:
        write_json_nobom(p_dir / fname, {
            "format_version": "1.10.0",
            "particle_effect": {
                "description": {
                    "identifier": pid,
                    "basic_render_parameters": {
                        "material": "particles_blend",
                        "texture": "textures/particle/mifjpn_physics_fx"
                    }
                },
                "components": {
                    "minecraft:emitter_rate_instant": {"num_particles": 1},
                    "minecraft:emitter_lifetime_once": {"active_time": 0.1},
                    "minecraft:emitter_shape_point": {
                        "direction": ["math.random(-0.22, 0.22)", 1.0, "math.random(-0.22, 0.22)"]
                    },
                    "minecraft:particle_lifetime_expression": {
                        "max_lifetime": f"math.random({life_lo}, {life_hi})"
                    },
                    "minecraft:particle_initial_speed": "math.random(0.45, 1.15)",
                    "minecraft:particle_initial_spin": {
                        "rotation": "math.random(0, 360)",
                        "rotation_rate": "math.random(-48, 48)"
                    },
                    "minecraft:particle_motion_dynamic": {
                        "linear_acceleration": [
                            "math.sin(variable.particle_age * 165.0 + variable.particle_random_1 * 360.0) * 0.85",
                            up_acc,
                            "math.cos(variable.particle_age * 145.0 + variable.particle_random_2 * 360.0) * 0.85"
                        ],
                        "linear_drag_coefficient": 1.15
                    },
                    "minecraft:particle_motion_collision": {
                        "collision_drag": 1.5,
                        "coefficient_of_restitution": 0.15,
                        "collision_radius": 0.12
                    },
                    "minecraft:particle_appearance_billboard": {
                        "size": [
                            f"{sz_base} * (0.65 + 1.45 * (variable.particle_age / variable.particle_lifetime))",
                            f"{sz_base} * (0.65 + 1.45 * (variable.particle_age / variable.particle_lifetime))"
                        ],
                        "facing_camera_mode": "rotate_xyz",
                        "uv": {
                            "texture_width": 128,
                            "texture_height": 128,
                            "uv": [0, 0],
                            "uv_size": [64, 64]
                        }
                    },
                    "minecraft:particle_appearance_lighting": {},
                    "minecraft:particle_appearance_tinting": {
                        "color": [
                            "0.34 + variable.particle_random_3 * 0.22",
                            "0.33 + variable.particle_random_3 * 0.22",
                            "0.35 + variable.particle_random_3 * 0.22",
                            "0.82 * (1.0 - math.pow(variable.particle_age / variable.particle_lifetime, 1.5))"
                        ]
                    }
                }
            }
        })

    for fname, pid, uv_x, uv_y, count in [
        ("melon_juice_burst.particle.json",   "mifjpn:melon_juice_burst",        64,  0, 36),
        ("pumpkin_pulp_burst.particle.json",  "mifjpn:pumpkin_pulp_burst",        0, 64, 36),
        ("breaking_melon_pulp.particle.json", "minecraft:breaking_item_terrain", 64,  0, 18),
    ]:
        write_json_nobom(p_dir / fname, {
            "format_version": "1.10.0",
            "particle_effect": {
                "description": {
                    "identifier": pid,
                    "basic_render_parameters": {
                        "material": "particles_alpha",
                        "texture": "textures/particle/mifjpn_physics_fx"
                    }
                },
                "components": {
                    "minecraft:emitter_rate_instant": {"num_particles": count},
                    "minecraft:emitter_lifetime_once": {"active_time": 0.12},
                    "minecraft:emitter_shape_box": {
                        "half_dimensions": [0.38, 0.38, 0.38],
                        "direction": "outwards"
                    },
                    "minecraft:particle_lifetime_expression": {
                        "max_lifetime": "math.random(0.55, 1.25)"
                    },
                    "minecraft:particle_initial_speed": "math.random(2.2, 5.2)",
                    "minecraft:particle_motion_dynamic": {
                        "linear_acceleration": [0.0, -14.8, 0.0],
                        "linear_drag_coefficient": 0.9
                    },
                    "minecraft:particle_motion_collision": {
                        "collision_drag": 6.0,
                        "coefficient_of_restitution": 0.22,
                        "collision_radius": 0.04
                    },
                    "minecraft:particle_appearance_billboard": {
                        "size": [
                            "0.085 * (1.0 - 0.35 * (variable.particle_age / variable.particle_lifetime))",
                            "0.085 * (1.0 - 0.35 * (variable.particle_age / variable.particle_lifetime))"
                        ],
                        "facing_camera_mode": "rotate_xyz",
                        "uv": {
                            "texture_width": 128,
                            "texture_height": 128,
                            "uv": [uv_x, uv_y],
                            "uv_size": [64, 64]
                        }
                    },
                    "minecraft:particle_appearance_lighting": {}
                }
            }
        })

    blocks_dir = pack_root / "textures" / "blocks"
    yy, xx = np.meshgrid(np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32), np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32), indexing="ij")
    n_flesh = fbm_periodic(xx, yy, base_period=8, octaves=4, seed=701)

    stripes = 0.5 + 0.5 * np.sin(xx * 2.0 * np.pi * 8.0 + (n_flesh - 0.5) * 1.4)
    mel_side = np.array([0.22, 0.48, 0.14], np.float32) * (1.0 - stripes[..., None]) + np.array([0.52, 0.78, 0.24], np.float32) * stripes[..., None]
    save_pbr_triplet(
        blocks_dir, "melon_side",
        np.concatenate([np.clip(np.rint(mel_side * 255.0), 0, 255).astype(np.uint8), np.full((res, res, 1), 255, dtype=np.uint8)], axis=-1),
        height_to_normal_dx_wrap(0.45 + stripes * 0.22 + n_flesh * 0.10, strength=3.4),
        np.stack([np.zeros((res, res), dtype=np.uint8), np.zeros((res, res), dtype=np.uint8), np.full((res, res), 36, dtype=np.uint8), np.full((res, res), 255, dtype=np.uint8)], axis=-1)
    )

    ribs = np.power(np.abs(np.sin(xx * np.pi * 6.0)), 0.65)
    pmp_side = np.array([0.68, 0.34, 0.08], np.float32) * (1.0 - ribs[..., None]) + np.array([0.92, 0.54, 0.14], np.float32) * ribs[..., None] * (0.88 + 0.22 * n_flesh[..., None])
    save_pbr_triplet(
        blocks_dir, "pumpkin_side",
        np.concatenate([np.clip(np.rint(np.clip(pmp_side, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8), np.full((res, res, 1), 255, dtype=np.uint8)], axis=-1),
        height_to_normal_dx_wrap(0.40 + ribs * 0.30 + n_flesh * 0.08, strength=3.8),
        np.stack([np.zeros((res, res), dtype=np.uint8), np.zeros((res, res), dtype=np.uint8), np.full((res, res), 42, dtype=np.uint8), np.full((res, res), 255, dtype=np.uint8)], axis=-1)
    )


def build_dynamic_door_physics_audio_and_hinge_pbr(pack_root: Path):
    snd_dir = pack_root / "sounds" / "mifjpn_physics"
    sr = 22050
    rng = np.random.default_rng(202609)

    t_wo = np.linspace(0.0, 0.42, int(sr * 0.42), endpoint=False, dtype=np.float32)
    latch_click = np.sin(2.0 * np.pi * 880.0 * t_wo) * np.exp(-t_wo * 95.0) * 0.42
    creak_freq = 290.0 + 85.0 * np.sin(2.0 * np.pi * 6.5 * t_wo)
    stick_slip = np.sin(2.0 * np.pi * np.cumsum(creak_freq) / sr) * np.power(np.maximum(0.0, np.sin(np.pi * np.clip((t_wo - 0.03) / 0.32, 0.0, 1.0))), 1.6) * 0.24
    wood_body = np.sin(2.0 * np.pi * 155.0 * t_wo) * np.exp(-np.maximum(t_wo - 0.04, 0.0) * 14.0) * 0.34
    save_mono_wav(snd_dir / "door_wood_open.wav", (latch_click + stick_slip + wood_body) * 0.78, sample_rate=sr)

    t_wc = np.linspace(0.0, 0.46, int(sr * 0.46), endpoint=False, dtype=np.float32)
    pre_creak = np.sin(2.0 * np.pi * 240.0 * t_wc) * np.clip(1.0 - np.abs(t_wc - 0.07) / 0.07, 0.0, 1.0) * 0.16
    dt1 = np.maximum(t_wc - 0.13, 0.0)
    slam_main = (np.sin(2.0 * np.pi * 112.0 * dt1) * 0.62 + np.sin(2.0 * np.pi * 265.0 * dt1) * np.exp(-dt1 * 38.0) * 0.34) * np.exp(-dt1 * 18.0) * (t_wc >= 0.13)
    dt2 = np.maximum(t_wc - 0.22, 0.0)
    rebound = np.sin(2.0 * np.pi * 128.0 * dt2) * np.exp(-dt2 * 32.0) * 0.24 * (t_wc >= 0.22)
    save_mono_wav(snd_dir / "door_wood_close.wav", (pre_creak + slam_main + rebound) * 0.80, sample_rate=sr)

    t_io = np.linspace(0.0, 0.48, int(sr * 0.48), endpoint=False, dtype=np.float32)
    m_ring = (np.sin(2.0 * np.pi * 410.0 * t_io) * 0.40 + np.sin(2.0 * np.pi * 685.0 * t_io) * 0.28 + np.sin(2.0 * np.pi * 1140.0 * t_io) * 0.16) * np.exp(-t_io * 10.5)
    m_scrape = np.convolve(rng.standard_normal(t_io.shape[0]).astype(np.float32), np.array([0.2, 0.6, 0.2], np.float32), mode="same") * np.exp(-t_io * 14.0) * 0.18
    save_mono_wav(snd_dir / "door_metal_kinetic.wav", (m_ring + m_scrape) * 0.76, sample_rate=sr)

    t_ju = np.linspace(0.0, 0.34, int(sr * 0.34), endpoint=False, dtype=np.float32)
    rind_crack = np.sin(2.0 * np.pi * 340.0 * t_ju) * np.exp(-t_ju * 48.0) * 0.45
    wet_bubbles = np.sin(2.0 * np.pi * (520.0 + 260.0 * np.sin(2.0 * np.pi * 24.0 * t_ju)) * t_ju) * np.exp(-t_ju * 16.0) * 0.38
    splash_air = rng.standard_normal(t_ju.shape[0]).astype(np.float32) * np.exp(-t_ju * 22.0) * 0.22
    save_mono_wav(snd_dir / "melon_pumpkin_juice.wav", (rind_crack + wet_bubbles + splash_air) * 0.80, sample_rate=sr)

    blocks_dir = pack_root / "textures" / "blocks"
    res = 128
    yy, xx = np.meshgrid(np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32), np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32), indexing="ij")
    n_grain = fbm_periodic(xx, yy * 3.0, base_period=8, octaves=4, seed=907)

    for is_iron, prefix, base_c, trim_c, met_v, rgh_v in [
        (False, "door_wood", (0.58, 0.44, 0.24), (0.38, 0.28, 0.15),   0.0, 152.0),
        (True,  "door_iron", (0.74, 0.77, 0.81), (0.54, 0.57, 0.62), 238.0,  46.0),
    ]:
        frame_u = (xx < 0.16) | (xx > 0.84) | (yy < 0.16) | (yy > 0.82) | (np.abs(xx - 0.50) < 0.055) | (np.abs(yy - 0.49) < 0.055)
        hinge_u = (xx < 0.22) & ((np.abs(yy - 0.22) < 0.045) | (np.abs(yy - 0.88) < 0.045))
        handle_u = (xx > 0.74) & (xx < 0.86) & (yy > 0.80) & (yy < 0.94)
        mask_u = frame_u | hinge_u | handle_u

        bc = np.array(base_c, np.float32) * (0.84 + 0.28 * n_grain[..., None])
        tc = np.array(trim_c, np.float32) * (0.82 + 0.30 * n_grain[..., None])
        hc = np.array([0.24, 0.26, 0.30], np.float32) if not is_iron else np.array([0.86, 0.88, 0.92], np.float32)

        rgb_u = np.where(frame_u[..., None], np.clip(bc, 0.0, 1.0), 0.0)
        rgb_u = np.where((hinge_u | handle_u)[..., None], hc, rgb_u)
        h_u = np.where(hinge_u | handle_u, 0.86, np.where(frame_u, 0.58 + n_grain * 0.12, 0.0))
        m_u = np.where(hinge_u | handle_u, 236.0, np.where(frame_u, met_v, 0.0))
        r_u = np.where(hinge_u | handle_u, 52.0, rgh_v)

        save_pbr_triplet(
            blocks_dir, f"{prefix}_upper",
            np.concatenate([np.clip(np.rint(rgb_u * 255.0), 0, 255).astype(np.uint8), np.where(mask_u, 255, 0).astype(np.uint8)[..., None]], axis=-1),
            height_to_normal_dx_wrap(h_u, strength=4.0),
            np.stack([np.clip(np.rint(m_u), 0, 255).astype(np.uint8), np.zeros((res, res), dtype=np.uint8), np.clip(np.rint(r_u), 0, 255).astype(np.uint8), np.full((res, res), 255, dtype=np.uint8)], axis=-1)
        )

        panel_l = (((xx > 0.18) & (xx < 0.45)) | ((xx > 0.55) & (xx < 0.82))) & (yy > 0.14) & (yy < 0.84)
        hinge_l = (xx < 0.22) & (np.abs(yy - 0.74) < 0.045)
        rgb_l = np.where(panel_l[..., None], np.clip(tc, 0.0, 1.0), np.clip(bc, 0.0, 1.0))
        rgb_l = np.where(hinge_l[..., None], hc, rgb_l)
        h_l = np.where(hinge_l, 0.86, np.where(panel_l, 0.38 + n_grain * 0.10, 0.62 + n_grain * 0.12))
        m_l = np.where(hinge_l, 236.0, met_v)
        r_l = np.where(hinge_l, 52.0, rgh_v)

        save_pbr_triplet(
            blocks_dir, f"{prefix}_lower",
            np.concatenate([np.clip(np.rint(rgb_l * 255.0), 0, 255).astype(np.uint8), np.full((res, res, 1), 255, dtype=np.uint8)], axis=-1),
            height_to_normal_dx_wrap(h_l, strength=4.0),
            np.stack([np.clip(np.rint(m_l), 0, 255).astype(np.uint8), np.zeros((res, res), dtype=np.uint8), np.clip(np.rint(r_l), 0, 255).astype(np.uint8), np.full((res, res), 255, dtype=np.uint8)], axis=-1)
        )

    write_json_nobom(pack_root / "sounds" / "sound_definitions.json", {
        "format_version": "1.14.0",
        "sound_definitions": {
            "random.door_open": {
                "category": "block",
                "sounds": [
                    {"name": "sounds/mifjpn_physics/door_wood_open", "volume": 0.90, "pitch": 1.0},
                    {"name": "sounds/mifjpn_physics/door_wood_open", "volume": 0.90, "pitch": 0.94}
                ]
            },
            "random.door_close": {
                "category": "block",
                "sounds": [
                    {"name": "sounds/mifjpn_physics/door_wood_close", "volume": 0.92, "pitch": 1.0},
                    {"name": "sounds/mifjpn_physics/door_wood_close", "volume": 0.92, "pitch": 0.95}
                ]
            },
            "open.wooden_door": {
                "category": "block",
                "sounds": [{"name": "sounds/mifjpn_physics/door_wood_open", "volume": 0.90}]
            },
            "close.wooden_door": {
                "category": "block",
                "sounds": [{"name": "sounds/mifjpn_physics/door_wood_close", "volume": 0.92}]
            },
            "open.wooden_trapdoor": {
                "category": "block",
                "sounds": [{"name": "sounds/mifjpn_physics/door_wood_open", "volume": 0.85, "pitch": 1.12}]
            },
            "close.wooden_trapdoor": {
                "category": "block",
                "sounds": [{"name": "sounds/mifjpn_physics/door_wood_close", "volume": 0.88, "pitch": 1.10}]
            },
            "open.fence_gate": {
                "category": "block",
                "sounds": [{"name": "sounds/mifjpn_physics/door_wood_open", "volume": 0.88, "pitch": 1.06}]
            },
            "close.fence_gate": {
                "category": "block",
                "sounds": [{"name": "sounds/mifjpn_physics/door_wood_close", "volume": 0.90, "pitch": 1.04}]
            },
            "open.iron_door": {
                "category": "block",
                "sounds": [{"name": "sounds/mifjpn_physics/door_metal_kinetic", "volume": 0.90, "pitch": 0.96}]
            },
            "close.iron_door": {
                "category": "block",
                "sounds": [{"name": "sounds/mifjpn_physics/door_metal_kinetic", "volume": 0.94, "pitch": 0.88}]
            },
            "open.iron_trapdoor": {
                "category": "block",
                "sounds": [{"name": "sounds/mifjpn_physics/door_metal_kinetic", "volume": 0.86, "pitch": 1.08}]
            },
            "close.iron_trapdoor": {
                "category": "block",
                "sounds": [{"name": "sounds/mifjpn_physics/door_metal_kinetic", "volume": 0.90, "pitch": 1.00}]
            },
            "block.pumpkin.carve": {
                "category": "block",
                "sounds": [{"name": "sounds/mifjpn_physics/melon_pumpkin_juice", "volume": 0.92}]
            }
        }
    })


def build_pack_icon(pack_root: Path):
    res = 128
    yy, xx = np.meshgrid(np.linspace(-1.0, 1.0, res, dtype=np.float32), np.linspace(-1.0, 1.0, res, dtype=np.float32), indexing="ij")
    r = np.sqrt(xx * xx + yy * yy)
    n1 = fbm_periodic((xx + 1.0) * 0.5, (yy + 1.0) * 0.5, base_period=6, octaves=4, seed=811)

    bg = (
        np.array([0.05, 0.09, 0.16], np.float32) * (1.0 - np.clip(r * 0.50, 0.0, 0.72))[..., None]
        + np.array([0.10, 0.36, 0.62], np.float32) * np.exp(-((yy + 0.1) ** 2) * 2.2)[..., None] * 0.55
    )

    sm_d = np.sqrt(((xx + 0.36 + 0.12 * np.sin(yy * 5.0)) / 0.28) ** 2 + ((yy + 0.22) / 0.58) ** 2)
    in_smoke = np.power(np.clip(1.0 - (sm_d + (n1 - 0.5) * 0.35), 0.0, 1.0), 1.4)
    canvas = bg * (1.0 - in_smoke[..., None] * 0.45) + np.array([0.78, 0.82, 0.88], np.float32) * (in_smoke[..., None] * 0.45)

    shards = [
        (0.18, -0.32, 0.16, (0.52, 0.78, 0.26)),
        (0.42, -0.44, 0.12, (0.94, 0.22, 0.28)),
        (0.46, -0.16, 0.13, (0.96, 0.56, 0.14)),
        (0.02, -0.48, 0.11, (0.64, 0.68, 0.74)),
        (0.28, -0.06, 0.14, (0.56, 0.60, 0.66)),
    ]
    for sx, sy, sr_sz, scol in shards:
        in_sh = (np.abs(xx - sx) <= sr_sz) & (np.abs(yy - sy) <= sr_sz)
        sh_hi = (yy - sy) < (-sr_sz * 0.35)
        c_sh = np.array(scol, np.float32) * np.where(sh_hi[..., None], 1.22, 0.86)
        canvas = np.where(in_sh[..., None], np.clip(c_sh, 0.0, 1.0), canvas)

    wave_y = 0.22 - 0.26 * np.sin((xx + 0.35) * 3.4) - 0.10 * np.cos(xx * 7.2)
    in_wave = yy >= wave_y
    foam_band = in_wave & (yy <= wave_y + 0.085 + n1 * 0.05)
    depth_t = np.clip((yy - wave_y) / 0.75, 0.0, 1.0)
    w_col = np.array([0.22, 0.72, 0.96], np.float32) * (1.0 - depth_t[..., None]) + np.array([0.06, 0.26, 0.54], np.float32) * depth_t[..., None]
    canvas = np.where(in_wave[..., None], w_col, canvas)
    canvas = np.where(foam_band[..., None], np.array([0.94, 0.99, 1.00], np.float32), canvas)

    border = ((np.abs(xx) > 0.92) | (np.abs(yy) > 0.92)) & ((np.abs(xx) < 0.97) & (np.abs(yy) < 0.97))
    canvas = np.where(border[..., None], np.array([0.36, 0.88, 0.98], np.float32), canvas)

    u8 = np.concatenate([np.clip(np.rint(np.clip(canvas, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8), np.full((res, res, 1), 255, dtype=np.uint8)], axis=-1)
    Image.fromarray(u8).save(pack_root / "pack_icon.png", format="PNG", compress_level=5)
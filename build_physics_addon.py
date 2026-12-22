#!/usr/bin/env python3
# Builds Mifjpn-Physics-Bedrock.mcaddon (RP + BP @minecraft/server Script API) & standalone .mcpack
import os, io, json, uuid, shutil, zipfile

RP_MCPACK = "Mifjpn-Physics-Bedrock.mcpack"
ADDON_OUT = "Mifjpn-Physics-Bedrock.mcaddon"

def duuid(k):
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, "mifjpn.physics.addon.v1." + k))

VOXEL_PARTICLE = {
    "format_version": "1.10.0",
    "particle_effect": {
        "description": {
            "identifier": "mifjpn:voxel_shatter_burst",
            "basic_render_parameters": {"material": "particles_alpha", "texture": "textures/particle/particles"}
        },
        "components": {
            "minecraft:emitter_rate_instant": {"num_particles": 26},
            "minecraft:emitter_lifetime_once": {"active_time": 0.15},
            "minecraft:emitter_shape_box": {"half_dimensions": [0.42, 0.42, 0.42], "direction": "outwards"},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.45, 0.95)"},
            "minecraft:particle_initial_speed": "math.random(1.8, 4.6)",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -13.5, 0], "linear_drag_coefficient": 1.6},
            "minecraft:particle_motion_collision": {"collision_drag": 4.0, "coefficient_of_restitution": 0.32, "collision_radius": 0.05},
            "minecraft:particle_appearance_billboard": {
                "size": ["math.random(0.05, 0.10)", "math.random(0.05, 0.10)"],
                "facing_camera_mode": "rotate_xyz",
                "uv": {"texture_width": 128, "texture_height": 128, "uv": [8, 0], "uv_size": [8, 8]}
            },
            "minecraft:particle_appearance_lighting": {}
        }
    }
}

def make_bp_js(juice_snd, wood_open_snd, wood_close_snd, metal_snd):
    return """import { world, system } from "@minecraft/server";

const JUICE_SND = """ + json.dumps(juice_snd) + """;
const WOOD_OPEN_SND = """ + json.dumps(wood_open_snd) + """;
const WOOD_CLOSE_SND = """ + json.dumps(wood_close_snd) + """;
const METAL_DOOR_SND = """ + json.dumps(metal_snd) + """;

function safeSpawn(dim, pid, pos) {
  try { dim.spawnParticle(pid, pos); } catch (e) {}
}

function safeSound(dim, sid, pos, vol, pitch) {
  if (!sid) return;
  try { dim.playSound(sid, pos, { volume: vol, pitch: pitch }); } catch (e) {}
}

if (world.afterEvents && world.afterEvents.playerBreakBlock) {
  world.afterEvents.playerBreakBlock.subscribe((ev) => {
    const dim = ev.dimension;
    const loc = ev.block.location;
    const id = ev.brokenBlockPermutation.type.id;
    const c = { x: loc.x + 0.5, y: loc.y + 0.5, z: loc.z + 0.5 };
    system.run(() => {
      if (id === "minecraft:melon_block") {
        safeSpawn(dim, "mifjpn:melon_juice_burst", c);
        safeSound(dim, JUICE_SND, c, 0.9, 1.0);
      } else if (id === "minecraft:pumpkin" || id === "minecraft:carved_pumpkin" || id === "minecraft:lit_pumpkin") {
        safeSpawn(dim, "mifjpn:pumpkin_pulp_burst", c);
        safeSound(dim, JUICE_SND, c, 0.85, 0.92);
      } else if (id !== "minecraft:air") {
        safeSpawn(dim, "mifjpn:voxel_shatter_burst", c);
        safeSpawn(dim, "minecraft:basic_smoke_particle", c);
      }
    });
  });
}

if (world.afterEvents && world.afterEvents.playerInteractWithBlock) {
  world.afterEvents.playerInteractWithBlock.subscribe((ev) => {
    const b = ev.block;
    if (!b) return;
    const id = b.typeId || "";
    if (id.indexOf("door") === -1 && id.indexOf("fence_gate") === -1) return;
    const dim = b.dimension;
    const loc = b.location;
    const c = { x: loc.x + 0.5, y: loc.y + 0.5, z: loc.z + 0.5 };
    const isOpen = Boolean(b.permutation && b.permutation.getState && b.permutation.getState("open_bit"));
    const isMetal = id.indexOf("iron") !== -1 || id.indexOf("copper") !== -1;
    system.run(() => {
      safeSpawn(dim, "minecraft:basic_smoke_particle", c);
      if (isMetal) {
        safeSound(dim, METAL_DOOR_SND, c, 0.8, isOpen ? 1.04 : 0.94);
      } else {
        safeSound(dim, isOpen ? WOOD_OPEN_SND : WOOD_CLOSE_SND, c, 0.8, 1.0);
      }
    });
  });
}

if (world.afterEvents && world.afterEvents.explosion) {
  world.afterEvents.explosion.subscribe((ev) => {
    const dim = ev.dimension;
    const blocks = ev.getImpactedBlocks ? ev.getImpactedBlocks() : [];
    const step = Math.max(1, Math.floor(blocks.length / 10));
    system.run(() => {
      for (let i = 0; i < blocks.length; i += step) {
        const loc = blocks[i].location;
        const c = { x: loc.x + 0.5, y: loc.y + 0.6, z: loc.z + 0.5 };
        safeSpawn(dim, "mifjpn:voxel_shatter_burst", c);
        safeSpawn(dim, "minecraft:campfire_smoke_particle", c);
      }
    });
  });
}
"""

def build_addon():
    root = os.path.dirname(os.path.abspath(__file__))
    rp_path = os.path.join(root, RP_MCPACK)
    if not os.path.isfile(rp_path):
        raise RuntimeError(f"{RP_MCPACK} が見つかりません。")

    rp_files = {}
    with zipfile.ZipFile(rp_path, "r") as zf:
        for n in zf.namelist():
            if not n.endswith("/"):
                rp_files[n] = zf.read(n)

    rp_mf = json.loads(rp_files["manifest.json"].decode("utf-8"))
    rp_uuid = rp_mf["header"]["uuid"]
    rp_ver = rp_mf["header"]["version"]
    rp_files["particles/voxel_shatter_burst.particle.json"] = json.dumps(VOXEL_PARTICLE, indent=2).encode("utf-8")

    sdefs = {}
    if "sounds/sound_definitions.json" in rp_files:
        sdefs = json.loads(rp_files["sounds/sound_definitions.json"].decode("utf-8")).get("sound_definitions", {})

    def pick_snd(substr, fallback):
        for k in sdefs:
            if substr in k.lower():
                return k
        return fallback

    juice_s = pick_snd("juice", pick_snd("melon", "random.eat"))
    wopen_s = pick_snd("wood_open", pick_snd("door_open", "random.door_open"))
    wclose_s = pick_snd("wood_close", pick_snd("door_close", "random.door_close"))
    metal_s = pick_snd("metal", "open.iron_door")

    # Updated RP .mcpack (with voxel_shatter_burst particle included)
    rp_buf = io.BytesIO()
    with zipfile.ZipFile(rp_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for k in sorted(rp_files):
            zf.writestr(k, rp_files[k])
    rp_bytes = rp_buf.getvalue()
    with open(rp_path, "wb") as f:
        f.write(rp_bytes)

    # Behavior Pack .mcpack
    bp_mf = {
        "format_version": 2,
        "header": {
            "name": "Mifjpn Physics Behavior (Bedrock)",
            "description": "Voxel Block Shatter, Melon/Pumpkin Pulp Splash, Door Kinetics & Explosion Plume Script API Behavior Pack (MIT)",
            "uuid": duuid("bp_header"),
            "version": rp_ver,
            "min_engine_version": [1, 21, 80]
        },
        "modules": [
            {"type": "data", "description": "Physics Behavior Data", "uuid": duuid("bp_data"), "version": rp_ver},
            {"type": "script", "language": "javascript", "description": "Physics Event Triggers", "uuid": duuid("bp_script"), "version": rp_ver, "entry": "scripts/main.js"}
        ],
        "dependencies": [
            {"module_name": "@minecraft/server", "version": "1.19.0"},
            {"uuid": rp_uuid, "version": rp_ver}
        ]
    }
    bp_buf = io.BytesIO()
    with zipfile.ZipFile(bp_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", json.dumps(bp_mf, indent=2))
        if "pack_icon.png" in rp_files:
            zf.writestr("pack_icon.png", rp_files["pack_icon.png"])
        zf.writestr("scripts/main.js", make_bp_js(juice_s, wopen_s, wclose_s, metal_s))
    bp_bytes = bp_buf.getvalue()

    addon_path = os.path.join(root, ADDON_OUT)
    with zipfile.ZipFile(addon_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("Mifjpn-Physics-Bedrock-RP.mcpack", rp_bytes)
        zf.writestr("Mifjpn-Physics-Bedrock-BP.mcpack", bp_bytes)

    shutil.rmtree(os.path.join(root, "Mifjpn-Physics-Bedrock"), ignore_errors=True)
    shutil.rmtree(os.path.join(root, "__pycache__"), ignore_errors=True)
    print(f"[Physics Addon OK] {ADDON_OUT} ({os.path.getsize(addon_path):,} bytes) + {RP_MCPACK}")

if __name__ == "__main__":
    build_addon()

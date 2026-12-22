import uuid
import time
import shutil
import zipfile
from pathlib import Path

from phys_solver import write_json_nobom
from phys_assets import (
    build_ocean_waves_height_1_4,
    build_fine_voxel_fracture_stages_and_shatter_particles,
    build_dynamic_door_physics_audio_and_hinge_pbr,
    build_pack_icon,
)

BASE_DIR = Path.cwd()
PACK_DIR = BASE_DIR / "Mifjpn-Physics-Bedrock"
MCPACK_PATH = BASE_DIR / "Mifjpn-Physics-Bedrock.mcpack"


def package_mcpack(src_dir: Path, mcpack_path: Path):
    if mcpack_path.exists():
        mcpack_path.unlink()
    with zipfile.ZipFile(mcpack_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for fp in sorted(src_dir.rglob("*")):
            if fp.is_file():
                zf.write(fp, fp.relative_to(src_dir).as_posix())


def main():
    t0 = time.perf_counter()
    if PACK_DIR.exists():
        shutil.rmtree(PACK_DIR)
    PACK_DIR.mkdir(parents=True, exist_ok=True)

    print("[1/4] Synthesizing RenderDragon / Vibrant Visuals Ocean Waves (Height 1.4, No Sodium/Iris) + 16-Frame Gerstner Water PBR...")
    build_ocean_waves_height_1_4(PACK_DIR, res=128, frames=16)

    print("[2/4] Synthesizing Fine Micro-Voxel Fracture Stages, Pulverizing Shatter Particles, Buoyant Smoke & Melon/Pumpkin Juice...")
    build_fine_voxel_fracture_stages_and_shatter_particles(PACK_DIR, res=128)

    print("[3/4] Synthesizing Dynamic Door / Trapdoor / Gate Hinge-Creak & Slam Resonance WAV Audio (Zero Ragdoll / Zero Item Gravity)...")
    build_dynamic_door_physics_audio_and_hinge_pbr(PACK_DIR)
    build_pack_icon(PACK_DIR)

    print("[4/4] Writing manifest.json (min_engine_version: [1, 26, 0]) & packaging Mifjpn-Physics-Bedrock.mcpack...")
    write_json_nobom(PACK_DIR / "manifest.json", {
        "format_version": 2,
        "header": {
            "name": "Mifjpn Ocean 1.4, Voxel Shatter & Smoke Physics (Bedrock)",
            "description": "Height-1.4 Shader Ocean Waves, Fine Micro-Voxel Block Shatter, Melon/Pumpkin Juice, Smoke & Door Acoustics (No Ragdolls/Item Gravity) for Bedrock 26.0+",
            "uuid": str(uuid.uuid5(uuid.NAMESPACE_DNS, "mifjpn.physics.bedrock.ocean14.shatter.header.v1")),
            "version": [1, 0, 0],
            "min_engine_version": [1, 26, 0]
        },
        "modules": [{
            "type": "resources",
            "uuid": str(uuid.uuid5(uuid.NAMESPACE_DNS, "mifjpn.physics.bedrock.ocean14.shatter.module.v1")),
            "version": [1, 0, 0]
        }],
        "capabilities": ["pbr"]
    })

    package_mcpack(PACK_DIR, MCPACK_PATH)
    elapsed = time.perf_counter() - t0
    print(f"[OK] Built {PACK_DIR.name} in {elapsed:.2f}s -> {MCPACK_PATH.name} ({MCPACK_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
import build_physics_addon
build_physics_addon.build_addon()

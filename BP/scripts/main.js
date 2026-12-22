import { world, system } from "@minecraft/server";

const JUICE_SND = "random.eat";
const WOOD_OPEN_SND = "random.door_open";
const WOOD_CLOSE_SND = "random.door_close";
const METAL_DOOR_SND = "open.iron_door";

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

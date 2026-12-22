#!/usr/bin/env python3
# Packages RP/ and BP/ source directories into .mcpack and .mcaddon (keeps RP/ and BP/ intact)
import os, io, zipfile

def zip_dir_bytes(src_dir):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, _, files in os.walk(src_dir):
            for fn in sorted(files):
                fp = os.path.join(root, fn)
                rel = os.path.relpath(fp, src_dir).replace(os.sep, "/")
                zf.write(fp, rel)
    return buf.getvalue()

def package_addon(base_name):
    root = os.path.dirname(os.path.abspath(__file__))
    rp_bytes = zip_dir_bytes(os.path.join(root, "RP"))
    bp_bytes = zip_dir_bytes(os.path.join(root, "BP"))
    with open(os.path.join(root, base_name + ".mcpack"), "wb") as f:
        f.write(rp_bytes)
    with zipfile.ZipFile(os.path.join(root, base_name + ".mcaddon"), "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(base_name + "-RP.mcpack", rp_bytes)
        zf.writestr(base_name + "-BP.mcpack", bp_bytes)
    print(f"[Packaged from RP/ + BP/] {base_name}.mcaddon & {base_name}.mcpack")

if __name__ == "__main__":
    package_addon("Mifjpn-Physics-Bedrock")

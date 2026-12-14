#!/usr/bin/env python3
"""Build a Widevine L3 add-on for LineageOS 16.0 on the Samsung SM-G361F (coreprimevelte).

The ROM does not ship Widevine: Google's Widevine CDM is closed source and not
redistributable. This script takes the two Widevine files from Samsung firmware
that you download yourself (Galaxy J3 2017, SM-J330FN, Android 9) and packs them
into a TWRP-flashable zip for your own phone. Nothing is downloaded and nothing
proprietary is in this script.

Usage:
    python3 make_widevine_addon.py <firmware>  [-o OUTPUT_DIR]

<firmware> can be:
  - the firmware zip (e.g. SM-J330FN_XEF_J330FNXXS4CUD5_fac.zip, it contains AP_*.tar.md5)
  - the AP_*.tar.md5 (or .tar) file itself
  - an extracted system.img / vendor.img (.lz4, Android sparse or raw ext4)
  - a folder holding vendor/lib/libwvhidl.so and
    vendor/bin/hw/android.hardware.drm@1.1-service.widevine

Needs Python 3.6+ and lz4: either the "lz4" command (apt install lz4,
brew install lz4, or lz4.exe from github.com/lz4/lz4 in PATH) or the Python
module (pip install lz4). Needs about 4 GB of free temporary disk space.

Output: widevine-l3-addon-coreprimevelte.zip (flash in TWRP 3.7 after the ROM;
it survives ROM updates through /system/addon.d) and
widevine-l3-addon-remove-coreprimevelte.zip (removes it again).
"""

import argparse
import hashlib
import io
import os
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import zipfile

# Files taken from the firmware: path inside the firmware's /system (or /vendor) -> add-on path
LIB = "vendor/lib/libwvhidl.so"
BIN = "vendor/bin/hw/android.hardware.drm@1.1-service.widevine"
WANTED = (LIB, BIN)

# md5 of the files in J330FNXXS4CUD5 (the version tested on the SM-G361F). Other Android 9
# J330FN firmware versions should work too, but are untested.
KNOWN_MD5 = {
    LIB: "aee6acc1b3993457933cd289c7a4abf3",
    BIN: "de796e50dc6044bd825ebbf6ff9ac686",
}

RC = """# Widevine L3 add-on (made by make_widevine_addon.py)
on property:init.svc.mediadrm=running
    mkdir /data/vendor/mediadrm 0770 media mediadrm
    # older ROM builds left this folder with a label the service can't write
    restorecon_recursive /data/vendor/mediadrm

service vendor.drm-widevine-hal-1-1 /vendor/bin/hw/android.hardware.drm@1.1-service.widevine
    class hal
    user media
    group media mediadrm drmrpc
    ioprio rt 4
    writepid /dev/cpuset/foreground/tasks
"""
RC_PATH = "vendor/etc/init/android.hardware.drm@1.1-service.widevine.rc"
ADDOND_PATH = "addon.d/75-widevine.sh"

ADDOND = """#!/sbin/sh
#
# ADDOND_VERSION=2
#
# /system/addon.d/75-widevine.sh
# Keeps the Widevine L3 add-on (made by make_widevine_addon.py) across LineageOS updates.
#

. /tmp/backuptool.functions

list_files() {
cat <<EOF
%s
%s
%s
EOF
}

case "$1" in
  backup)
    list_files | while read FILE DUMMY; do
      backup_file $S/"$FILE"
    done
  ;;
  restore)
    list_files | while read FILE REPLACEMENT; do
      R=""
      [ -n "$REPLACEMENT" ] && R="$S/$REPLACEMENT"
      [ -f "$C/$S/$FILE" ] && restore_file $S/"$FILE" "$R"
    done
  ;;
  pre-backup)
  ;;
  post-backup)
  ;;
  pre-restore)
  ;;
  post-restore)
  ;;
esac
""" % (LIB, BIN, RC_PATH)

# path, owner uid, gid, mode, SELinux label (as on the ROM)
INSTALL = (
    (LIB, 0, 0, "0644", "u:object_r:vendor_file:s0"),
    (BIN, 0, 2000, "0755", "u:object_r:hal_drm_default_exec:s0"),
    (RC_PATH, 0, 0, "0644", "u:object_r:vendor_configs_file:s0"),
    (ADDOND_PATH, 0, 0, "0755", "u:object_r:system_file:s0"),
)

INSTALLER = r"""#!/sbin/sh
# Widevine L3 add-on installer for LineageOS 16.0, Samsung SM-G361F (coreprimevelte)
OUTFD=$2
ZIP="$3"

ui_print() {
  echo "ui_print $1" > /proc/self/fd/$OUTFD
  echo "ui_print" > /proc/self/fd/$OUTFD
}
abort() {
  ui_print "Error: $1"
  umount /system 2>/dev/null
  exit 1
}

ui_print "Widevine L3 add-on for LineageOS 16.0 (SM-G361F)"
mount /system 2>/dev/null
mount -o rw,remount /system 2>/dev/null
[ -f /system/build.prop ] || abort "can't mount /system"
grep -q "^ro.lineage.version=16.0-.*coreprimevelte" /system/build.prop \
  || abort "this add-on is only for LineageOS 16.0 on the SM-G361F"
grep -q "IDrmFactory/widevine" /system/vendor/etc/vintf/manifest.xml \
  || abort "this ROM build doesn't declare the Widevine HAL: update the ROM first"

T=/tmp/widevine-addon
rm -rf $T
mkdir -p $T
unzip -o "$ZIP" -d $T >/dev/null || abort "can't extract the add-on"

inst() { # path uid gid mode label
  mkdir -p "$(dirname /system/$1)"
  cp -f "$T/system/$1" "/system/$1" || abort "can't write /system/$1"
  chown $2:$3 "/system/$1"
  chmod $4 "/system/$1"
  chcon $5 "/system/$1" || ui_print "Warning: can't label /system/$1"
  ui_print "  /system/$1"
}
@INST@
rm -rf $T
sync
umount /system 2>/dev/null || umount -l /system 2>/dev/null
ui_print "Done. Widevine L3 starts with the next boot."
exit 0
"""

REMOVER = r"""#!/sbin/sh
# Removes the Widevine L3 add-on (LineageOS 16.0, SM-G361F)
OUTFD=$2
ui_print() {
  echo "ui_print $1" > /proc/self/fd/$OUTFD
  echo "ui_print" > /proc/self/fd/$OUTFD
}
ui_print "Removing the Widevine L3 add-on"
mount /system 2>/dev/null
mount -o rw,remount /system 2>/dev/null
if [ ! -f /system/build.prop ]; then
  ui_print "Error: can't mount /system"
  exit 1
fi
@RM@
sync
umount /system 2>/dev/null || umount -l /system 2>/dev/null
ui_print "Done."
exit 0
"""


def fail(msg):
    sys.exit("error: " + msg)


# ---------------------------------------------------------------- lz4

def lz4_to_file(src, dst):
    """Decompress an lz4 frame stream (file object) into dst (file object)."""
    try:
        import lz4.frame  # pip install lz4
        dec = lz4.frame.LZ4FrameDecompressor()
        while True:
            chunk = src.read(1 << 20)
            if not chunk:
                break
            while chunk:
                if dec.eof:  # concatenated frames
                    dec = lz4.frame.LZ4FrameDecompressor()
                dst.write(dec.decompress(chunk))
                chunk = dec.unused_data if dec.eof else b""
        return
    except ImportError:
        pass
    exe = shutil.which("lz4") or shutil.which("lz4.exe")
    if not exe:
        fail("lz4 is needed: install the lz4 command or run: pip install lz4")
    dst.flush()
    p = subprocess.Popen([exe, "-d", "-c"], stdin=subprocess.PIPE, stdout=dst)
    try:
        while True:
            chunk = src.read(1 << 20)
            if not chunk:
                break
            p.stdin.write(chunk)
    finally:
        p.stdin.close()
    if p.wait() != 0:
        fail("lz4 failed")


# ---------------------------------------------------------------- images

class Image:
    """Random access to a raw or Android sparse image."""

    SPARSE_MAGIC = 0xED26FF3A

    def __init__(self, f):
        self.f = f
        f.seek(0)
        hdr = f.read(28)
        self.chunks = None
        if len(hdr) == 28 and struct.unpack("<I", hdr[:4])[0] == self.SPARSE_MAGIC:
            (_, _, _, fhs, chs, self.bs, _, nchunks, _) = struct.unpack("<IHHHHIIII", hdr)
            pos, blk, self.chunks = fhs, 0, []
            for _ in range(nchunks):
                f.seek(pos)
                ctype, _, csz, tsz = struct.unpack("<HHII", f.read(12))
                data = pos + chs
                if ctype == 0xCAC1:    # raw
                    self.chunks.append((blk, csz, "raw", data))
                elif ctype == 0xCAC2:  # fill
                    f.seek(data)
                    self.chunks.append((blk, csz, "fill", f.read(4)))
                elif ctype == 0xCAC3:  # don't care
                    self.chunks.append((blk, csz, "zero", None))
                if ctype != 0xCAC4:    # crc chunks take no blocks
                    blk += csz
                pos += tsz

    def read(self, off, n):
        if self.chunks is None:
            self.f.seek(off)
            return self.f.read(n)
        out = bytearray()
        while n > 0:
            blk = off // self.bs
            for start, cnt, kind, val in self.chunks:
                if start <= blk < start + cnt:
                    break
            else:
                out += bytes(n)
                break
            inner = off - start * self.bs
            take = min(n, cnt * self.bs - inner)
            if kind == "raw":
                self.f.seek(val + inner)
                out += self.f.read(take)
            elif kind == "fill":
                rep = val * ((inner % 4 + take) // 4 + 2)
                out += rep[inner % 4: inner % 4 + take]
            else:
                out += bytes(take)
            off += take
            n -= take
        return bytes(out)


class Ext4:
    """Just enough ext4 to read regular files by path."""

    def __init__(self, img):
        self.img = img
        sb = img.read(1024, 1024)
        if struct.unpack_from("<H", sb, 0x38)[0] != 0xEF53:
            raise ValueError("not an ext4 image")
        self.bs = 1024 << struct.unpack_from("<I", sb, 0x18)[0]
        self.ipg = struct.unpack_from("<I", sb, 0x28)[0]
        self.isz = struct.unpack_from("<H", sb, 0x58)[0]
        incompat = struct.unpack_from("<I", sb, 0x60)[0]
        self.dsz = struct.unpack_from("<H", sb, 0xFE)[0] if incompat & 0x80 else 32
        self.dsz = self.dsz or 32
        first = struct.unpack_from("<I", sb, 0x14)[0]
        self.gdt = (first + 1) * self.bs

    def inode(self, ino):
        g, i = divmod(ino - 1, self.ipg)
        d = self.img.read(self.gdt + g * self.dsz, self.dsz)
        table = struct.unpack_from("<I", d, 8)[0]
        if self.dsz >= 64:
            table |= struct.unpack_from("<I", d, 0x28)[0] << 32
        return self.img.read(table * self.bs + i * self.isz, self.isz)

    def _extents(self, node):
        magic, entries, _, depth = struct.unpack_from("<HHHH", node, 0)
        if magic != 0xF30A:
            raise ValueError("unsupported file layout (no extents)")
        for k in range(entries):
            e = node[12 + 12 * k: 24 + 12 * k]
            if depth == 0:
                lblk, ln, hi, lo = struct.unpack("<IHHI", e)
                yield lblk, (hi << 32) | lo, ln if ln <= 32768 else ln - 32768, ln > 32768
            else:
                _, lo, hi = struct.unpack("<IIH", e[:10])
                child = self.img.read(((hi << 32) | lo) * self.bs, self.bs)
                for x in self._extents(child):
                    yield x

    def data(self, ino):
        node = self.inode(ino)
        size = struct.unpack_from("<I", node, 4)[0] | (struct.unpack_from("<I", node, 0x6C)[0] << 32)
        flags = struct.unpack_from("<I", node, 0x20)[0]
        if flags & 0x10000000:  # inline data
            return node[0x28:0x28 + 60][:size]
        if not flags & 0x80000:
            raise ValueError("unsupported file layout (no extents)")
        out = bytearray(size)
        for lblk, pblk, ln, uninit in self._extents(node[0x28:0x28 + 60]):
            off = lblk * self.bs
            if off >= size:
                continue
            n = min(ln * self.bs, size - off)
            if not uninit:
                out[off:off + n] = self.img.read(pblk * self.bs, n)
        return bytes(out)

    def mode(self, ino):
        return struct.unpack_from("<H", self.inode(ino), 0)[0] & 0xF000

    def lookup(self, path):
        ino = 2
        for name in path.strip("/").split("/"):
            if self.mode(ino) != 0x4000:  # not a directory (e.g. a symlink)
                return None
            d, pos, found = self.data(ino), 0, None
            while pos + 8 <= len(d):
                child, rec, nlen = struct.unpack_from("<IHB", d, pos)
                if rec < 8:
                    break
                if child and d[pos + 8: pos + 8 + nlen] == name.encode():
                    found = child
                    break
                pos += rec
            if not found:
                return None
            ino = found
        return ino if self.mode(ino) == 0x8000 else None


def search_image(path, found):
    """Look for the wanted files in an ext4 (raw or sparse) image file."""
    with open(path, "rb") as f:
        try:
            fs = Ext4(Image(f))
        except ValueError:
            return
        for want in WANTED:
            if want in found:
                continue
            # system image (system root or system-as-root) or vendor image
            for cand in (want, "system/" + want, want[len("vendor/"):]):
                ino = fs.lookup(cand)
                if ino:
                    found[want] = fs.data(ino)
                    print("  found /%s" % cand)
                    break


# ---------------------------------------------------------------- firmware input

IMAGE_NAMES = ("vendor.img", "system.img", "system.img.ext4")


def from_tar(fileobj, tmpdir, found):
    with tarfile.open(fileobj=fileobj, mode="r|") as tar:
        for m in tar:
            name = os.path.basename(m.name)
            base = name[:-4] if name.endswith(".lz4") else name
            if base not in IMAGE_NAMES or not m.isfile():
                continue
            print("extracting %s (%d MB)..." % (name, m.size >> 20))
            out = os.path.join(tmpdir, base)
            src = tar.extractfile(m)
            with open(out, "wb") as dst:
                if name.endswith(".lz4"):
                    lz4_to_file(src, dst)
                else:
                    shutil.copyfileobj(src, dst, 1 << 20)
            search_image(out, found)
            os.remove(out)
            if len(found) == len(WANTED):
                return


def collect(src, tmpdir):
    found = {}
    if os.path.isdir(src):
        for want in WANTED:
            for cand in (want, "system/" + want, want[len("vendor/"):]):
                p = os.path.join(src, *cand.split("/"))
                if os.path.isfile(p):
                    with open(p, "rb") as f:
                        found[want] = f.read()
                    break
    elif zipfile.is_zipfile(src):
        with zipfile.ZipFile(src) as z:
            aps = [n for n in z.namelist() if os.path.basename(n).startswith("AP_")]
            if not aps:
                fail("no AP_*.tar.md5 in %s" % src)
            print("reading %s from the zip" % aps[0])
            with z.open(aps[0]) as ap:
                from_tar(ap, tmpdir, found)
    elif tarfile.is_tarfile(src) or src.endswith(".tar.md5"):
        with open(src, "rb") as f:
            from_tar(f, tmpdir, found)
    else:
        path = src
        if src.endswith(".lz4"):
            path = os.path.join(tmpdir, "image")
            print("decompressing %s..." % os.path.basename(src))
            with open(src, "rb") as s, open(path, "wb") as d:
                lz4_to_file(s, d)
        search_image(path, found)
    missing = [w for w in WANTED if w not in found]
    if missing:
        fail("not found in %s: %s (is this SM-J330FN Android 9 firmware?)" % (src, ", ".join(missing)))
    return found


# ---------------------------------------------------------------- add-on zips

def zip_add(z, name, data, mode=0o644):
    info = zipfile.ZipInfo(name, date_time=(2026, 12, 14, 0, 0, 0))
    info.external_attr = (0o100000 | mode) << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    z.writestr(info, data)


def write_addon(found, outdir):
    files = dict(found)
    files[RC_PATH] = RC.encode()
    files[ADDOND_PATH] = ADDOND.encode()
    inst = "\n".join("inst %s %d %d %s %s" % i for i in INSTALL)
    out = os.path.join(outdir, "widevine-l3-addon-coreprimevelte.zip")
    with zipfile.ZipFile(out, "w") as z:
        zip_add(z, "META-INF/com/google/android/update-binary", INSTALLER.replace("@INST@", inst).encode(), 0o755)
        zip_add(z, "META-INF/com/google/android/updater-script", b"# dummy, the installer is update-binary\n")
        for path, *_ in INSTALL:
            zip_add(z, "system/" + path, files[path])
    rm = "\n".join('rm -f "/system/%s" && ui_print "  removed /system/%s"' % (p, p) for p, *_ in INSTALL)
    out2 = os.path.join(outdir, "widevine-l3-addon-remove-coreprimevelte.zip")
    with zipfile.ZipFile(out2, "w") as z:
        zip_add(z, "META-INF/com/google/android/update-binary", REMOVER.replace("@RM@", rm).encode(), 0o755)
        zip_add(z, "META-INF/com/google/android/updater-script", b"# dummy, the installer is update-binary\n")
    return out, out2


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("firmware", help="SM-J330FN firmware zip, AP tar(.md5), image, or folder")
    ap.add_argument("-o", "--output", default=".", help="output folder (default: current folder)")
    ap.add_argument("--tmp", help="folder for temporary files (needs ~4 GB)")
    args = ap.parse_args()
    if not os.path.exists(args.firmware):
        fail("no such file: " + args.firmware)
    os.makedirs(args.output, exist_ok=True)
    tmpdir = tempfile.mkdtemp(prefix="wvaddon-", dir=args.tmp)
    try:
        found = collect(args.firmware, tmpdir)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
    for path, data in found.items():
        md5 = hashlib.md5(data).hexdigest()
        tag = "tested version" if md5 == KNOWN_MD5[path] else "WARNING: untested version"
        print("%s  %s  (%s)" % (md5, path, tag))
    out, out2 = write_addon(found, args.output)
    print("\nwrote %s\n      %s" % (out, out2))
    print("Flash the add-on in TWRP after the ROM; it is kept across ROM updates.")
    print("Don't share the add-on zip: it contains Google/Samsung files.")


if __name__ == "__main__":
    main()

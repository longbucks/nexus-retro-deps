#!/usr/bin/env python3
"""
Deterministic packager and Mach-O auditor for Bucks Labs open-source
x86_64 macOS runtime libraries for Nexus Retro (WS12WineCX24.0.7_7).
"""

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
from pathlib import Path

VERSION = os.environ.get("BUNDLE_VERSION", "1.0.0")
WORK_ROOT = Path(os.environ.get("WORK_ROOT", "/tmp/nr-oss-bundle"))
SRC_DIR = Path(os.environ.get("SRC_DIR", str(WORK_ROOT / "sources")))
BUILD_DIR = Path(os.environ.get("BUILD_DIR", str(WORK_ROOT / "build")))
PREFIX = Path(os.environ.get("PREFIX", str(WORK_ROOT / "stage-prefix")))
OUT_DIR = Path(os.environ.get("OUT_DIR", str(WORK_ROOT / "out")))
SOURCE_DATE_EPOCH = int(os.environ.get("SOURCE_DATE_EPOCH", "1767052800"))

RELEASE_TAG = f"deps-nexus-retro-libs-{VERSION}"
LIBS_PREFIX = f"bucks-nexus-retro-libs-{VERSION}"
SOURCES_PREFIX = f"bucks-nexus-retro-libs-{VERSION}-sources"
LIBS_ARCHIVE = OUT_DIR / f"{LIBS_PREFIX}.tar.xz"
SOURCES_ARCHIVE = OUT_DIR / f"{SOURCES_PREFIX}.tar.xz"

# Complete component inventory (every included library & upstream source)
COMPONENTS = [
    {
        "name": "libinotify-kqueue",
        "version": "20240724",
        "license": "MIT",
        "copyleft": False,
        "url": "https://github.com/libinotify-kqueue/libinotify-kqueue/archive/refs/tags/20240724.tar.gz",
        "source_file": "libinotify-kqueue-20240724.tar.gz",
        "license_files": [("libinotify-kqueue-20240724/LICENSE", "libinotify-kqueue-MIT.txt")],
        "reason": "Direct @rpath/libinotify.0.dylib dependency of Wine bin/wineserver and lib/wine/x86_64-unix/winebus.so",
    },
    {
        "name": "zlib",
        "version": "1.3.1",
        "license": "Zlib",
        "copyleft": False,
        "url": "https://github.com/madler/zlib/releases/download/v1.3.1/zlib-1.3.1.tar.xz",
        "source_file": "zlib-1.3.1.tar.xz",
        "license_files": [("zlib-1.3.1/LICENSE", "zlib-Zlib.txt")],
        "reason": "Transitive dependency of FreeType, libpng, GnuTLS, GLib/GIO, and GStreamer plugins",
    },
    {
        "name": "bzip2",
        "version": "1.0.8",
        "license": "bzip2-1.0.6",
        "copyleft": False,
        "url": "https://sourceware.org/pub/bzip2/bzip2-1.0.8.tar.gz",
        "source_file": "bzip2-1.0.8.tar.gz",
        "license_files": [("bzip2-1.0.8/LICENSE", "bzip2-1.0.6.txt")],
        "reason": "Transitive dependency of FreeType and GStreamer matroska plugin",
    },
    {
        "name": "libpng",
        "version": "1.6.50",
        "license": "libpng-2.0",
        "copyleft": False,
        "url": "https://github.com/pnggroup/libpng/archive/refs/tags/v1.6.50.tar.gz",
        "source_file": "libpng-1.6.50.tar.gz",
        "license_files": [("libpng-1.6.50/LICENSE", "libpng-2.0.txt")],
        "reason": "Transitive dependency of FreeType (PNG bitmap/color fonts) and GStreamer png plugin",
    },
    {
        "name": "brotli",
        "version": "1.2.1",
        "license": "MIT",
        "copyleft": False,
        "url": "https://github.com/google/brotli/archive/refs/tags/v1.2.1.tar.gz",
        "source_file": "brotli-1.2.1.tar.gz",
        "license_files": [("brotli-1.2.1/LICENSE", "brotli-MIT.txt")],
        "reason": "Transitive dependency of FreeType (WOFF2 font decompression: libbrotlidec + libbrotlicommon)",
    },
    {
        "name": "FreeType",
        "version": "2.14.3",
        "license": "FTL OR GPL-2.0-or-later (distributed under FTL)",
        "copyleft": False,
        "url": "https://download.savannah.gnu.org/releases/freetype/freetype-2.14.3.tar.xz",
        "source_file": "freetype-2.14.3.tar.xz",
        "license_files": [
            ("freetype-2.14.3/LICENSE.TXT", "FreeType-LICENSE.txt"),
            ("freetype-2.14.3/docs/FTL.TXT", "FreeType-FTL.txt"),
        ],
        "reason": "dlopen(\"libfreetype.6.dylib\") dependency of Wine win32u.so and dwrite.so for font rendering",
    },
    {
        "name": "GNU libiconv",
        "version": "1.18",
        "license": "LGPL-2.1-or-later",
        "copyleft": True,
        "url": "https://ftp.gnu.org/gnu/libiconv/libiconv-1.18.tar.gz",
        "source_file": "libiconv-1.18.tar.gz",
        "license_files": [("libiconv-1.18/COPYING.LIB", "GNU-libiconv-LGPL-2.1.txt")],
        "reason": "Transitive dependency of GNU gettext (libintl), libunistring, libidn2, GnuTLS, and GLib",
    },
    {
        "name": "GNU gettext (gettext-runtime / libintl)",
        "version": "0.25.1",
        "license": "LGPL-2.1-or-later",
        "copyleft": True,
        "url": "https://ftp.gnu.org/gnu/gettext/gettext-0.25.1.tar.xz",
        "source_file": "gettext-0.25.1.tar.xz",
        "license_files": [
            ("gettext-0.25.1/gettext-runtime/COPYING", "GNU-gettext-runtime-COPYING.txt"),
            ("gettext-0.25.1/gettext-runtime/intl/COPYING.LIB", "GNU-libintl-LGPL-2.1.txt"),
        ],
        "reason": "Direct @rpath/libintl.8.dylib dependency of Wine winegstreamer.so and transitive dep of GLib/GStreamer/GnuTLS/libidn2",
    },
    {
        "name": "GNU GMP",
        "version": "6.3.0",
        "license": "LGPL-3.0-or-later OR GPL-2.0-or-later",
        "copyleft": True,
        "url": "https://ftp.gnu.org/gnu/gmp/gmp-6.3.0.tar.xz",
        "source_file": "gmp-6.3.0.tar.xz",
        "license_files": [
            ("gmp-6.3.0/COPYING.LESSERv3", "GNU-GMP-LGPL-3.0.txt"),
            ("gmp-6.3.0/COPYINGv2", "GNU-GMP-GPL-2.0.txt"),
            ("gmp-6.3.0/COPYINGv3", "GNU-GMP-GPL-3.0.txt"),
        ],
        "reason": "Transitive cryptographic arithmetic dependency of Nettle (libhogweed) and GnuTLS",
    },
    {
        "name": "GNU Nettle",
        "version": "3.10.2",
        "license": "LGPL-3.0-or-later OR GPL-2.0-or-later",
        "copyleft": True,
        "url": "https://ftp.gnu.org/gnu/nettle/nettle-3.10.2.tar.gz",
        "source_file": "nettle-3.10.2.tar.gz",
        "license_files": [
            ("nettle-3.10.2/COPYING.LESSERv3", "GNU-Nettle-LGPL-3.0.txt"),
            ("nettle-3.10.2/COPYINGv2", "GNU-Nettle-GPL-2.0.txt"),
            ("nettle-3.10.2/COPYINGv3", "GNU-Nettle-GPL-3.0.txt"),
        ],
        "reason": "Transitive cryptographic primitives (libnettle, libhogweed) dependency of GnuTLS",
    },
    {
        "name": "GNU libtasn1",
        "version": "4.20.0",
        "license": "LGPL-2.1-or-later",
        "copyleft": True,
        "url": "https://ftp.gnu.org/gnu/libtasn1/libtasn1-4.20.0.tar.gz",
        "source_file": "libtasn1-4.20.0.tar.gz",
        "license_files": [("libtasn1-4.20.0/COPYING.LESSERv2", "GNU-libtasn1-LGPL-2.1.txt")],
        "reason": "Transitive ASN.1 parser dependency of GnuTLS",
    },
    {
        "name": "GNU libunistring",
        "version": "1.3",
        "license": "LGPL-3.0-or-later OR GPL-2.0-or-later",
        "copyleft": True,
        "url": "https://ftp.gnu.org/gnu/libunistring/libunistring-1.3.tar.xz",
        "source_file": "libunistring-1.3.tar.xz",
        "license_files": [
            ("libunistring-1.3/COPYING.LIB", "GNU-libunistring-LGPL-3.0.txt"),
            ("libunistring-1.3/COPYING", "GNU-libunistring-GPL-3.0.txt"),
        ],
        "reason": "Transitive Unicode normalization dependency of libidn2 and GnuTLS",
    },
    {
        "name": "GNU libidn2",
        "version": "2.3.8",
        "license": "LGPL-3.0-or-later OR GPL-2.0-or-later",
        "copyleft": True,
        "url": "https://ftp.gnu.org/gnu/libidn/libidn2-2.3.8.tar.gz",
        "source_file": "libidn2-2.3.8.tar.gz",
        "license_files": [
            ("libidn2-2.3.8/COPYING.LESSERv3", "GNU-libidn2-LGPL-3.0.txt"),
            ("libidn2-2.3.8/COPYINGv2", "GNU-libidn2-GPL-2.0.txt"),
            ("libidn2-2.3.8/COPYING.unicode", "GNU-libidn2-Unicode.txt"),
        ],
        "reason": "Transitive IDNA hostname dependency of GnuTLS",
    },
    {
        "name": "GnuTLS",
        "version": "3.8.14",
        "license": "LGPL-2.1-or-later",
        "copyleft": True,
        "url": "https://www.gnupg.org/ftp/gcrypt/gnutls/v3.8/gnutls-3.8.14.tar.xz",
        "source_file": "gnutls-3.8.14.tar.xz",
        "license_files": [("gnutls-3.8.14/COPYING.LESSERv2", "GnuTLS-LGPL-2.1.txt")],
        "reason": "dlopen(\"libgnutls.30.dylib\") dependency of Wine bcrypt.so, crypt32.so, and secur32.so (TLS/HTTPS/crypto)",
    },
    {
        "name": "SDL2",
        "version": "2.32.10",
        "license": "Zlib",
        "copyleft": False,
        "url": "https://github.com/libsdl-org/SDL/releases/download/release-2.32.10/SDL2-2.32.10.tar.gz",
        "source_file": "SDL2-2.32.10.tar.gz",
        "license_files": [("SDL2-2.32.10/LICENSE.txt", "SDL2-Zlib.txt")],
        "reason": "dlopen(\"libSDL2-2.0.0.dylib\") dependency of Wine winebus.so for controller/gamepad HID support",
    },
    {
        "name": "MoltenVK",
        "version": "1.4.0",
        "license": "Apache-2.0",
        "copyleft": False,
        "url": "https://github.com/KhronosGroup/MoltenVK/releases/download/v1.4.0/MoltenVK-macos.tar",
        "source_url": "https://github.com/KhronosGroup/MoltenVK/archive/refs/tags/v1.4.0.tar.gz",
        "binary_release_file": "MoltenVK-1.4.0-macos.tar",
        "source_file": "MoltenVK-1.4.0-src.tar.gz",
        "license_files": [("MoltenVK-1.4.0/MoltenVK/LICENSE", "MoltenVK-Apache-2.0.txt")],
        "reason": "dlopen(\"libMoltenVK.dylib\") dependency of Wine winemac.so (Vulkan-over-Metal). Extracted x86_64 slice (minos 10.15) from unmodified official Khronos Group release binary.",
    },
    {
        "name": "libffi",
        "version": "3.4.8",
        "license": "MIT",
        "copyleft": False,
        "url": "https://github.com/libffi/libffi/releases/download/v3.4.8/libffi-3.4.8.tar.gz",
        "source_file": "libffi-3.4.8.tar.gz",
        "license_files": [("libffi-3.4.8/LICENSE", "libffi-MIT.txt")],
        "reason": "Transitive dependency of GLib (libgobject-2.0.0.dylib)",
    },
    {
        "name": "PCRE2",
        "version": "10.50",
        "license": "BSD-3-Clause",
        "copyleft": False,
        "url": "https://github.com/PCRE2Project/pcre2/releases/download/pcre2-10.50/pcre2-10.50.tar.bz2",
        "source_file": "pcre2-10.50.tar.bz2",
        "license_files": [("pcre2-10.50/LICENCE.md", "PCRE2-BSD-3-Clause.txt")],
        "reason": "Transitive dependency of GLib (libglib-2.0.0.dylib)",
    },
    {
        "name": "GLib",
        "version": "2.84.4",
        "license": "LGPL-2.1-or-later",
        "copyleft": True,
        "url": "https://download.gnome.org/sources/glib/2.84/glib-2.84.4.tar.xz",
        "source_file": "glib-2.84.4.tar.xz",
        "license_files": [("glib-2.84.4/LICENSES/LGPL-2.1-or-later.txt", "GLib-LGPL-2.1-or-later.txt")],
        "reason": "Direct @rpath/libglib-2.0.0.dylib & @rpath/libgobject-2.0.0.dylib dependencies of Wine winegstreamer.so and transitive dep of GStreamer",
    },
    {
        "name": "GStreamer",
        "version": "1.28.10",
        "license": "LGPL-2.1-or-later",
        "copyleft": True,
        "url": "https://gstreamer.freedesktop.org/src/gstreamer/gstreamer-1.28.10.tar.xz",
        "source_file": "gstreamer-1.28.10.tar.xz",
        "license_files": [("gstreamer-1.28.10/COPYING", "GStreamer-LGPL-2.1.txt")],
        "reason": "Direct @rpath/libgstreamer-1.0.0.dylib & @rpath/libgstbase-1.0.0.dylib dependencies of Wine winegstreamer.so, plus coreelements plugin and gst-plugin-scanner",
    },
    {
        "name": "GStreamer gst-plugins-base",
        "version": "1.28.10",
        "license": "LGPL-2.1-or-later",
        "copyleft": True,
        "url": "https://gstreamer.freedesktop.org/src/gst-plugins-base/gst-plugins-base-1.28.10.tar.xz",
        "source_file": "gst-plugins-base-1.28.10.tar.xz",
        "license_files": [("gst-plugins-base-1.28.10/COPYING", "GStreamer-Base-LGPL-2.1.txt")],
        "reason": "Direct @rpath/libgstaudio/video/tag-1.0.0.dylib dependencies of Wine winegstreamer.so plus playback/convert/typefind LGPL plugins",
    },
    {
        "name": "GStreamer gst-plugins-good",
        "version": "1.28.10",
        "license": "LGPL-2.1-or-later",
        "copyleft": True,
        "url": "https://gstreamer.freedesktop.org/src/gst-plugins-good/gst-plugins-good-1.28.10.tar.xz",
        "source_file": "gst-plugins-good-1.28.10.tar.xz",
        "license_files": [("gst-plugins-good-1.28.10/COPYING", "GStreamer-Good-LGPL-2.1.txt")],
        "reason": "LGPL runtime demuxer/parser/audio/video plugins loaded dynamically by GStreamer for Wine media playback (no gst-plugins-ugly / no GPL plugins)",
    },
]

# Unused helper dylibs built as byproducts that nothing in the Wine/GStreamer closure uses
EXCLUDED_UNUSED_BUILT_DYLIBS = {
    "libgirepository-2.0.0.dylib",
    "libgirepository-2.0.dylib",
    "libpcre2-posix.3.dylib",
    "libpcre2-posix.dylib",
    "libbrotlienc.1.2.1.dylib",
    "libbrotlienc.1.dylib",
    "libbrotlienc.dylib",
    "libcharset.1.dylib",
    "libcharset.dylib",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def is_macho(path: Path) -> bool:
    if path.is_symlink() or not path.is_file():
        return False
    with open(path, "rb") as f:
        magic = f.read(4)
    return magic in (
        b"\xcf\xfa\xed\xfe",
        b"\xfe\xed\xfa\xcf",
        b"\xce\xfa\xed\xfe",
        b"\xfe\xed\xfa\xce",
        b"\xca\xfe\xba\xbe",
        b"\xbe\xba\xfe\xca",
    )


def run_cmd(cmd, **kwargs):
    subprocess.run(cmd, check=True, **kwargs)


def otool_deps(path: Path):
    out = subprocess.check_output(["otool", "-L", str(path)], text=True)
    lines = out.splitlines()[1:]
    deps = []
    for line in lines:
        s = line.strip()
        if not s:
            continue
        dep = s.split(" (", 1)[0]
        deps.append(dep)
    return deps


def otool_id(path: Path):
    out = subprocess.check_output(["otool", "-D", str(path)], text=True)
    lines = [l.strip() for l in out.splitlines() if l.strip()]
    return lines[1] if len(lines) > 1 else None


def otool_rpaths(path: Path):
    out = subprocess.check_output(["otool", "-l", str(path)], text=True)
    rpaths = []
    lines = out.splitlines()
    for i, l in enumerate(lines):
        if l.strip() == "cmd LC_RPATH":
            for j in range(i + 1, min(i + 5, len(lines))):
                s = lines[j].strip()
                if s.startswith("path "):
                    rpaths.append(s.split()[1])
                    break
    return rpaths


def otool_minos(path: Path):
    out = subprocess.check_output(["otool", "-l", str(path)], text=True)
    lines = out.splitlines()
    for i, l in enumerate(lines):
        s = l.strip()
        if s.startswith("minos "):
            return s.split()[1]
        if s.startswith("version ") and i > 1 and "LC_VERSION_MIN_MACOSX" in lines[i - 2]:
            return s.split()[1]
    return None


def parse_ver(v: str):
    return tuple(int(x) for x in v.split("."))


def fixup_macho(path: Path, is_plugin_or_helper: bool):
    os.chmod(path, 0o755)
    # Remove any old signature first so strip / install_name_tool never complain
    subprocess.run(["codesign", "--remove-signature", str(path)], stderr=subprocess.DEVNULL)

    # Strip local debug symbols (removes absolute /tmp N_OSO debug paths)
    if path.suffix == ".dylib":
        subprocess.run(["strip", "-x", str(path)], check=True)
    else:
        subprocess.run(["strip", "-u", "-r", str(path)], check=True)

    # Rewrite install_name for dylibs
    cur_id = otool_id(path)
    if path.suffix == ".dylib":
        desired_id = f"@rpath/{path.name}"
        if cur_id and cur_id != desired_id:
            run_cmd(["install_name_tool", "-id", desired_id, str(path)])

    # Rewrite all non-system dependencies to @rpath/<basename>
    for dep in otool_deps(path):
        if dep == cur_id:
            continue
        if dep.startswith("/usr/lib/") or dep.startswith("/System/Library/"):
            continue
        base = os.path.basename(dep)
        desired = f"@rpath/{base}"
        if dep != desired:
            run_cmd(["install_name_tool", "-change", dep, desired, str(path)])

    # Replace all LC_RPATH entries with clean relative rpath
    for rp in otool_rpaths(path):
        run_cmd(["install_name_tool", "-delete_rpath", rp, str(path)])
    desired_rp = "@loader_path/.." if is_plugin_or_helper else "@loader_path"
    run_cmd(["install_name_tool", "-add_rpath", desired_rp, str(path)])

    # Ad-hoc codesign with no timestamp for clean macOS loading
    run_cmd(["codesign", "--force", "--sign", "-", "--timestamp=none", str(path)], stderr=subprocess.DEVNULL)


def stage_library_tree() -> Path:
    stage_root = WORK_ROOT / "pkg" / LIBS_PREFIX
    if stage_root.exists():
        shutil.rmtree(stage_root)

    fw_dir = stage_root / "Contents" / "Frameworks"
    gst_plug_dir = fw_dir / "gstreamer-1.0"
    vk_icd_dir = stage_root / "Contents" / "Resources" / "vulkan" / "icd.d"
    gst_presets_dir = stage_root / "Contents" / "Resources" / "gstreamer-1.0" / "presets"
    gst_base_share_dir = stage_root / "Contents" / "Resources" / "gst-plugins-base" / "1.0"
    lic_dir = stage_root / "LICENSES"

    for d in [fw_dir, gst_plug_dir, vk_icd_dir, gst_presets_dir, gst_base_share_dir, lic_dir]:
        d.mkdir(parents=True, exist_ok=True)

    # Copy top-level dylibs and symlinks from stage-prefix/lib and stage-prefix/Frameworks
    for src_dir in [PREFIX / "lib", PREFIX / "Frameworks"]:
        for item in sorted(src_dir.iterdir()):
            if item.name in EXCLUDED_UNUSED_BUILT_DYLIBS:
                continue
            if item.is_dir():
                continue
            if not (item.name.endswith(".dylib") or ".dylib" in item.name):
                continue
            dest = fw_dir / item.name
            if item.is_symlink():
                target = os.readlink(item)
                # Ensure symlink target is relative basename
                os.symlink(os.path.basename(target), dest)
            else:
                shutil.copy2(item, dest)

    # Copy GStreamer plugins + gst-plugin-scanner
    src_gst_dir = PREFIX / "Frameworks" / "gstreamer-1.0"
    for item in sorted(src_gst_dir.iterdir()):
        if item.is_dir():
            continue
        if item.suffix == ".dylib" or item.name == "gst-plugin-scanner":
            shutil.copy2(item, gst_plug_dir / item.name)

    # Write MoltenVK_icd.json pointing cleanly to ../../../Frameworks/libMoltenVK.dylib
    icd_json = {
        "file_format_version": "1.0.0",
        "ICD": {
            "library_path": "../../../Frameworks/libMoltenVK.dylib",
            "api_version": "1.4.0",
            "is_portability_driver": False,
        },
    }
    (vk_icd_dir / "MoltenVK_icd.json").write_text(json.dumps(icd_json, indent=4) + "\n", encoding="utf-8")

    # Copy GStreamer runtime data files
    prs_src = PREFIX / "share" / "gstreamer-1.0" / "presets" / "GstQTMux.prs"
    if prs_src.exists():
        shutil.copy2(prs_src, gst_presets_dir / "GstQTMux.prs")
    dict_src = PREFIX / "share" / "gst-plugins-base" / "1.0" / "license-translations.dict"
    if dict_src.exists():
        shutil.copy2(dict_src, gst_base_share_dir / "license-translations.dict")

    # Fixup Mach-O headers & rpaths on every single binary
    print("==> Rewriting Mach-O install names, rpaths, and stripping debug paths...")
    macho_files = []
    for p in sorted(fw_dir.iterdir()):
        if is_macho(p):
            fixup_macho(p, is_plugin_or_helper=False)
            macho_files.append((p, False))
    for p in sorted(gst_plug_dir.iterdir()):
        if is_macho(p):
            fixup_macho(p, is_plugin_or_helper=True)
            macho_files.append((p, True))
    print(f"    Processed {len(macho_files)} x86_64 Mach-O binaries.")

    # Copy verbatim license texts into LICENSES/
    for comp in COMPONENTS:
        for rel_src, dest_name in comp["license_files"]:
            src_path = BUILD_DIR / rel_src
            if not src_path.is_file():
                raise FileNotFoundError(f"Missing license file: {src_path}")
            shutil.copy2(src_path, lic_dir / dest_name)

    # Write NOTICE and SOURCE-OFFER
    notice_text = build_notice_text()
    source_offer_text = build_source_offer_text()
    (stage_root / "NOTICE").write_text(notice_text, encoding="utf-8")
    (stage_root / "SOURCE-OFFER").write_text(source_offer_text, encoding="utf-8")

    # Strict audit before archiving
    audit_staged_tree(stage_root, macho_files)
    return stage_root


def build_notice_text() -> str:
    lines = [
        f"Bucks Labs Open-Source Runtime Library Bundle for Nexus Retro ({VERSION})",
        "========================================================================",
        "",
        "This archive contains open-source x86_64 macOS shared libraries and runtime",
        "plugins built or collected from unmodified upstream open-source releases for",
        "use by Nexus Retro with the pinned WineCX 24.0.7 engine.",
        "",
        "This bundle intentionally EXCLUDES Apple Game Porting Toolkit / D3DMetal,",
        "the proprietary Sikarugir launcher, SikarugirSdk.framework, Configure.app,",
        "and GPL-only GStreamer plugins (such as gst-plugins-ugly / x264 / a52dec).",
        "",
        "Verbatim license texts for every included component are provided in LICENSES/.",
        "Corresponding source code for all LGPL/GPL (and permissive source-built)",
        "components is provided alongside this release; see SOURCE-OFFER.",
        "",
        "Included Components",
        "-------------------",
        "",
    ]
    for comp in COMPONENTS:
        src_fn = comp["source_file"]
        src_hash = sha256_file(SRC_DIR / src_fn)
        lines.append(f"- {comp['name']} {comp['version']}")
        lines.append(f"  License: {comp['license']}")
        lines.append(f"  Upstream URL: {comp['url']}")
        if "binary_release_file" in comp:
            bin_fn = comp["binary_release_file"]
            bin_hash = sha256_file(SRC_DIR / bin_fn)
            lines.append(f"  Upstream binary archive: {bin_fn} (SHA-256: {bin_hash})")
            lines.append(f"  Upstream source URL: {comp['source_url']}")
        lines.append(f"  Upstream source archive: {src_fn} (SHA-256: {src_hash})")
        lines.append(f"  License file(s): {', '.join('LICENSES/' + dst for _, dst in comp['license_files'])}")
        lines.append(f"  Purpose: {comp['reason']}")
        lines.append("")
    return "\n".join(lines)


def build_source_offer_text() -> str:
    release_base = f"https://github.com/longbucks/nexus-retro/releases/download/{RELEASE_TAG}"
    lines = [
        f"Corresponding Source Code Offer — {LIBS_PREFIX}",
        "================================================================",
        "",
        "This bundle distributes dynamically linked libraries licensed under the GNU",
        "Lesser General Public License (LGPL-2.1-or-later and LGPL-3.0-or-later, dual",
        "licensed with GPL-2.0-or-later where applicable), as well as permissively",
        "licensed open-source libraries (MIT, Zlib, BSD-3-Clause, Apache-2.0, FTL,",
        "libpng-2.0, bzip2-1.0.6). See NOTICE and LICENSES/ for the complete inventory.",
        "",
        "How to Obtain Corresponding Source Code",
        "---------------------------------------",
        "The complete corresponding source code archive for every LGPL/GPL component",
        "(as well as every source-built permissive component and MoltenVK source),",
        "together with the exact build and packaging scripts (build-oss-libs.sh and",
        "package-oss-libs.py) and upstream SHA-256 checksums, is hosted directly on",
        "the same GitHub Release as this binary library bundle:",
        "",
        f"  {release_base}/{SOURCES_PREFIX}.tar.xz",
        "",
        "All LGPL/GPL libraries in this bundle are built directly from unmodified",
        "upstream source tarballs with no proprietary patches.",
        "",
        "LGPL/GPL Components Covered in the Corresponding Source Archive:",
    ]
    for comp in COMPONENTS:
        if comp["copyleft"]:
            lines.append(f"  - {comp['name']} {comp['version']} ({comp['license']}): upstream-sources/{comp['source_file']}")
    lines.extend([
        "",
        "Right to Modify and Replace LGPL Libraries",
        "------------------------------------------",
        "In accordance with the GNU Lesser General Public License (LGPL-2.1 and",
        "LGPL-3.0), recipients are free to modify, rebuild, and replace any of the",
        "LGPL-licensed shared libraries (.dylib) in this bundle for use with Nexus",
        "Retro. Because these libraries are dynamically linked and loaded by Wine as",
        "an external process:",
        "",
        "  1. You may rebuild any library from the corresponding source archive using",
        "     the included build-oss-libs.sh script (or your own build configuration).",
        "  2. You may run Nexus Retro with your modified Wine/library installation via",
        "     the standard WINE_PATH environment variable (outside the checksum-sealed",
        "     managed CX24 directory, which verifies archive integrity against tampering).",
        "",
    ])
    return "\n".join(lines)


def audit_staged_tree(stage_root: Path, macho_files):
    print("==> Running strict Mach-O, symlink, and license-hygiene audit...")
    fw_dir = stage_root / "Contents" / "Frameworks"
    fw_entries = {p.name for p in fw_dir.iterdir()}

    # 1. Verify required Wine CX24 runtime libraries exist
    required_for_wine = [
        "libinotify.0.dylib",
        "libintl.8.dylib",
        "libglib-2.0.0.dylib",
        "libgobject-2.0.0.dylib",
        "libgstreamer-1.0.0.dylib",
        "libgstbase-1.0.0.dylib",
        "libgstaudio-1.0.0.dylib",
        "libgstvideo-1.0.0.dylib",
        "libgsttag-1.0.0.dylib",
        "libMoltenVK.dylib",
        "libSDL2-2.0.0.dylib",
        "libfreetype.6.dylib",
        "libgnutls.30.dylib",
    ]
    missing_req = [x for x in required_for_wine if x not in fw_entries]
    if missing_req:
        raise RuntimeError(f"Missing required Wine runtime libraries: {missing_req}")

    # 2. Verify every Mach-O file: x86_64 only, minos <= 10.15, no host paths, all @rpath deps present
    errors = []
    for p, is_plug in macho_files:
        archs = subprocess.check_output(["lipo", "-archs", str(p)], text=True).strip().split()
        if archs != ["x86_64"]:
            errors.append(f"{p.name}: bad archs {archs}")

        minos = otool_minos(p)
        if not minos or parse_ver(minos) > (10, 15):
            errors.append(f"{p.name}: minos={minos} exceeds 10.15")

        rpaths = otool_rpaths(p)
        expected_rp = ["@loader_path/.."] if is_plug else ["@loader_path"]
        if rpaths != expected_rp:
            errors.append(f"{p.name}: rpaths={rpaths}, expected {expected_rp}")

        cur_id = otool_id(p)
        for dep in otool_deps(p):
            if dep == cur_id:
                continue
            if dep.startswith("/usr/lib/") or dep.startswith("/System/Library/"):
                continue
            if any(bad in dep for bad in ("/tmp/", "/opt/homebrew", "/usr/local", "/Users/")):
                errors.append(f"{p.name}: forbidden host path dep {dep}")
                continue
            if not dep.startswith("@rpath/"):
                errors.append(f"{p.name}: non-@rpath dep {dep}")
                continue
            target_name = dep[len("@rpath/"):]
            if target_name not in fw_entries:
                errors.append(f"{p.name}: unresolved @rpath dep {dep}")

    # 3. Verify symlinks stay inside stage_root and no forbidden filenames exist
    forbidden_patterns = re.compile(
        r"(d3dmetal|gptk|d3dshared|sikarugir|wineskin|configure\.app|kosmickrisp|x264|a52dec|mpeg2dec|avcodec|ugly)",
        re.IGNORECASE,
    )
    for root, dirs, files in os.walk(stage_root):
        for name in list(dirs) + list(files):
            full = Path(root) / name
            rel = str(full.relative_to(stage_root))
            if forbidden_patterns.search(rel):
                errors.append(f"Forbidden file/dir present: {rel}")
            if full.is_symlink():
                link_target = os.readlink(full)
                if os.path.isabs(link_target):
                    errors.append(f"Absolute symlink: {rel} -> {link_target}")
                resolved = (full.parent / link_target).resolve()
                if not str(resolved).startswith(str(stage_root.resolve())):
                    errors.append(f"Escaping symlink: {rel} -> {link_target}")
                if not resolved.exists():
                    errors.append(f"Dangling symlink: {rel} -> {link_target}")

    if errors:
        raise RuntimeError("Audit FAILED:\n  " + "\n  ".join(errors))
    print(f"    Audit PASSED: {len(macho_files)} x86_64 Mach-O binaries, minos <= 10.15, 0 missing deps, 0 forbidden files.")


def create_reproducible_tar_xz(root_dir: Path, archive_path: Path):
    print(f"==> Creating reproducible archive {archive_path.name} ...")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tmp_tar = archive_path.with_suffix("") # .tar
    if tmp_tar.exists():
        tmp_tar.unlink()
    if archive_path.exists():
        archive_path.unlink()

    base_parent = root_dir.parent
    top_name = root_dir.name

    # Collect all entries in deterministic lexicographical order
    all_paths = [root_dir]
    for cur_root, dirs, files in os.walk(root_dir):
        dirs.sort()
        files.sort()
        for d in dirs:
            all_paths.append(Path(cur_root) / d)
        for f in files:
            all_paths.append(Path(cur_root) / f)

    with tarfile.open(tmp_tar, "w", format=tarfile.USTAR_FORMAT) as tf:
        for p in all_paths:
            arcname = str(p.relative_to(base_parent)).replace(os.sep, "/")
            st = os.lstat(p)
            ti = tarfile.TarInfo(name=arcname)
            ti.mtime = SOURCE_DATE_EPOCH
            ti.uid = 0
            ti.gid = 0
            ti.uname = "root"
            ti.gname = "wheel"
            if stat.S_ISLNK(st.st_mode):
                ti.type = tarfile.SYMTYPE
                ti.linkname = os.readlink(p)
                ti.mode = 0o755
                ti.size = 0
                tf.addfile(ti)
            elif stat.S_ISDIR(st.st_mode):
                ti.type = tarfile.DIRTYPE
                ti.mode = 0o755
                ti.size = 0
                tf.addfile(ti)
            elif stat.S_ISREG(st.st_mode):
                ti.type = tarfile.REGTYPE
                is_exec = bool(st.st_mode & 0o111)
                ti.mode = 0o755 if is_exec else 0o644
                ti.size = st.st_size
                with open(p, "rb") as fh:
                    tf.addfile(ti, fh)
            else:
                raise RuntimeError(f"Unsupported entry type in archive: {p}")

    # Compress with single-threaded xz -6 for deterministic output
    run_cmd(["/opt/homebrew/bin/xz", "-6", "--threads=1", "-f", str(tmp_tar)])
    size = archive_path.stat().st_size
    digest = sha256_file(archive_path)
    print(f"    Wrote {archive_path} ({size:,} bytes, sha256={digest})")


def stage_sources_tree(libs_stage_root: Path) -> Path:
    src_stage = WORK_ROOT / "pkg" / SOURCES_PREFIX
    if src_stage.exists():
        shutil.rmtree(src_stage)
    up_dir = src_stage / "upstream-sources"
    up_dir.mkdir(parents=True, exist_ok=True)

    upstream_sums = []
    for comp in COMPONENTS:
        fn = comp["source_file"]
        src_path = SRC_DIR / fn
        if not src_path.is_file():
            raise FileNotFoundError(f"Missing upstream source tarball: {src_path}")
        shutil.copy2(src_path, up_dir / fn)
        upstream_sums.append(f"{sha256_file(src_path)}  upstream-sources/{fn}")
        if "binary_release_file" in comp:
            bfn = comp["binary_release_file"]
            bpath = SRC_DIR / bfn
            upstream_sums.append(f"# Official Khronos binary release (not duplicated in sources archive): {sha256_file(bpath)}  {bfn}")

    # Copy build and packaging scripts + NOTICE + SOURCE-OFFER + LICENSES
    shutil.copy2(WORK_ROOT / "build-oss-libs.sh", src_stage / "build-oss-libs.sh")
    os.chmod(src_stage / "build-oss-libs.sh", 0o755)
    shutil.copy2(WORK_ROOT / "package-oss-libs.py", src_stage / "package-oss-libs.py")
    os.chmod(src_stage / "package-oss-libs.py", 0o755)
    shutil.copy2(libs_stage_root / "NOTICE", src_stage / "NOTICE")
    shutil.copy2(libs_stage_root / "SOURCE-OFFER", src_stage / "SOURCE-OFFER")
    shutil.copytree(libs_stage_root / "LICENSES", src_stage / "LICENSES")
    (src_stage / "UPSTREAM-SHA256SUMS").write_text("\n".join(sorted(upstream_sums)) + "\n", encoding="utf-8")
    return src_stage


def main():
    libs_stage = stage_library_tree()
    create_reproducible_tar_xz(libs_stage, LIBS_ARCHIVE)

    src_stage = stage_sources_tree(libs_stage)
    create_reproducible_tar_xz(src_stage, SOURCES_ARCHIVE)

    # Write SHA256SUMS covering every artifact
    sums = [
        f"{sha256_file(LIBS_ARCHIVE)}  {LIBS_ARCHIVE.name}",
        f"{sha256_file(SOURCES_ARCHIVE)}  {SOURCES_ARCHIVE.name}",
    ]
    sums_path = OUT_DIR / "SHA256SUMS"
    sums_path.write_text("\n".join(sums) + "\n", encoding="utf-8")
    print("==> SHA256SUMS:")
    print(sums_path.read_text())


if __name__ == "__main__":
    main()

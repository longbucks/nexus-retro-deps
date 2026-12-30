# Nexus Retro open-source dependencies

This repository hosts the open-source runtime libraries used by Nexus Retro on macOS (x86_64, macOS 10.15 or later; runs under Rosetta 2 on Apple silicon). The libraries are rebuilt directly from unmodified upstream source releases, with no proprietary patches. MoltenVK is the x86_64 slice extracted from the official Khronos Group release binary. Library install names and paths are adjusted so the libraries are relocatable, and the binaries are ad-hoc signed.

This repository contains only these dependency files, their sources, licenses, and build scripts. It does not include the Wine engine itself, Apple Game Porting Toolkit / D3DMetal, proprietary launchers, or GPL-only GStreamer plugins.

## Downloads — 1.0.0

All downloads are available without a GitHub account from [libs-1.0.0](https://github.com/longbucks/nexus-retro-deps/releases/tag/libs-1.0.0):

- [bucks-nexus-retro-libs-1.0.0.tar.xz](https://github.com/longbucks/nexus-retro-deps/releases/download/libs-1.0.0/bucks-nexus-retro-libs-1.0.0.tar.xz): runtime libraries and GStreamer plugins.
- [bucks-nexus-retro-libs-1.0.0-sources.tar.xz](https://github.com/longbucks/nexus-retro-deps/releases/download/libs-1.0.0/bucks-nexus-retro-libs-1.0.0-sources.tar.xz): corresponding upstream source archives, build scripts, licenses, and upstream checksums.
- [SHA256SUMS](https://github.com/longbucks/nexus-retro-deps/releases/download/libs-1.0.0/SHA256SUMS): checksums for both archives.

### SHA-256 checksums

```text
a955d0760f21648891ec5712d134272be09579338a8183d0d595d0714925bf90  bucks-nexus-retro-libs-1.0.0.tar.xz
237b1bceca6e83dfce838923ad266f63637de00abcf1602f595f99d689beca52  bucks-nexus-retro-libs-1.0.0-sources.tar.xz
758bf0695331f303dfe7bcd0c76b9fba9f7c926062d42fb67b7ccc2fb60d9504  SHA256SUMS
```

To verify the downloaded archives, run `shasum -a 256 -c SHA256SUMS` in the directory containing them.

## Components and licenses

Each component remains under its own upstream license. See [NOTICE](NOTICE) for upstream versions and source checksums, and [LICENSES/](LICENSES/) for the full license texts.

| Component | License | License text |
| --- | --- | --- |
| [libinotify-kqueue 20240724](https://github.com/libinotify-kqueue/libinotify-kqueue/archive/refs/tags/20240724.tar.gz) | MIT | [libinotify-kqueue-MIT.txt](LICENSES/libinotify-kqueue-MIT.txt) |
| [zlib 1.3.1](https://github.com/madler/zlib/releases/download/v1.3.1/zlib-1.3.1.tar.xz) | Zlib | [zlib-Zlib.txt](LICENSES/zlib-Zlib.txt) |
| [bzip2 1.0.8](https://sourceware.org/pub/bzip2/bzip2-1.0.8.tar.gz) | bzip2-1.0.6 | [bzip2-1.0.6.txt](LICENSES/bzip2-1.0.6.txt) |
| [libpng 1.6.50](https://github.com/pnggroup/libpng/archive/refs/tags/v1.6.50.tar.gz) | libpng-2.0 | [libpng-2.0.txt](LICENSES/libpng-2.0.txt) |
| [brotli 1.2.1](https://github.com/google/brotli/archive/refs/tags/v1.2.1.tar.gz) | MIT | [brotli-MIT.txt](LICENSES/brotli-MIT.txt) |
| [FreeType 2.14.3](https://download.savannah.gnu.org/releases/freetype/freetype-2.14.3.tar.xz) | FTL OR GPL-2.0-or-later (distributed under FTL) | [FreeType-LICENSE.txt](LICENSES/FreeType-LICENSE.txt), [FreeType-FTL.txt](LICENSES/FreeType-FTL.txt) |
| [GNU libiconv 1.18](https://ftp.gnu.org/gnu/libiconv/libiconv-1.18.tar.gz) | LGPL-2.1-or-later | [GNU-libiconv-LGPL-2.1.txt](LICENSES/GNU-libiconv-LGPL-2.1.txt) |
| [GNU gettext (gettext-runtime / libintl) 0.25.1](https://ftp.gnu.org/gnu/gettext/gettext-0.25.1.tar.xz) | LGPL-2.1-or-later | [GNU-gettext-runtime-COPYING.txt](LICENSES/GNU-gettext-runtime-COPYING.txt), [GNU-libintl-LGPL-2.1.txt](LICENSES/GNU-libintl-LGPL-2.1.txt) |
| [GNU GMP 6.3.0](https://ftp.gnu.org/gnu/gmp/gmp-6.3.0.tar.xz) | LGPL-3.0-or-later OR GPL-2.0-or-later | [GNU-GMP-LGPL-3.0.txt](LICENSES/GNU-GMP-LGPL-3.0.txt), [GNU-GMP-GPL-2.0.txt](LICENSES/GNU-GMP-GPL-2.0.txt), [GNU-GMP-GPL-3.0.txt](LICENSES/GNU-GMP-GPL-3.0.txt) |
| [GNU Nettle 3.10.2](https://ftp.gnu.org/gnu/nettle/nettle-3.10.2.tar.gz) | LGPL-3.0-or-later OR GPL-2.0-or-later | [GNU-Nettle-LGPL-3.0.txt](LICENSES/GNU-Nettle-LGPL-3.0.txt), [GNU-Nettle-GPL-2.0.txt](LICENSES/GNU-Nettle-GPL-2.0.txt), [GNU-Nettle-GPL-3.0.txt](LICENSES/GNU-Nettle-GPL-3.0.txt) |
| [GNU libtasn1 4.20.0](https://ftp.gnu.org/gnu/libtasn1/libtasn1-4.20.0.tar.gz) | LGPL-2.1-or-later | [GNU-libtasn1-LGPL-2.1.txt](LICENSES/GNU-libtasn1-LGPL-2.1.txt) |
| [GNU libunistring 1.3](https://ftp.gnu.org/gnu/libunistring/libunistring-1.3.tar.xz) | LGPL-3.0-or-later OR GPL-2.0-or-later | [GNU-libunistring-LGPL-3.0.txt](LICENSES/GNU-libunistring-LGPL-3.0.txt), [GNU-libunistring-GPL-3.0.txt](LICENSES/GNU-libunistring-GPL-3.0.txt) |
| [GNU libidn2 2.3.8](https://ftp.gnu.org/gnu/libidn/libidn2-2.3.8.tar.gz) | LGPL-3.0-or-later OR GPL-2.0-or-later | [GNU-libidn2-LGPL-3.0.txt](LICENSES/GNU-libidn2-LGPL-3.0.txt), [GNU-libidn2-GPL-2.0.txt](LICENSES/GNU-libidn2-GPL-2.0.txt), [GNU-libidn2-Unicode.txt](LICENSES/GNU-libidn2-Unicode.txt) |
| [GnuTLS 3.8.14](https://www.gnupg.org/ftp/gcrypt/gnutls/v3.8/gnutls-3.8.14.tar.xz) | LGPL-2.1-or-later | [GnuTLS-LGPL-2.1.txt](LICENSES/GnuTLS-LGPL-2.1.txt) |
| [SDL2 2.32.10](https://github.com/libsdl-org/SDL/releases/download/release-2.32.10/SDL2-2.32.10.tar.gz) | Zlib | [SDL2-Zlib.txt](LICENSES/SDL2-Zlib.txt) |
| [MoltenVK 1.4.0](https://github.com/KhronosGroup/MoltenVK/releases/download/v1.4.0/MoltenVK-macos.tar) | Apache-2.0 | [MoltenVK-Apache-2.0.txt](LICENSES/MoltenVK-Apache-2.0.txt) |
| [libffi 3.4.8](https://github.com/libffi/libffi/releases/download/v3.4.8/libffi-3.4.8.tar.gz) | MIT | [libffi-MIT.txt](LICENSES/libffi-MIT.txt) |
| [PCRE2 10.50](https://github.com/PCRE2Project/pcre2/releases/download/pcre2-10.50/pcre2-10.50.tar.bz2) | BSD-3-Clause | [PCRE2-BSD-3-Clause.txt](LICENSES/PCRE2-BSD-3-Clause.txt) |
| [GLib 2.84.4](https://download.gnome.org/sources/glib/2.84/glib-2.84.4.tar.xz) | LGPL-2.1-or-later | [GLib-LGPL-2.1-or-later.txt](LICENSES/GLib-LGPL-2.1-or-later.txt) |
| [GStreamer 1.28.10](https://gstreamer.freedesktop.org/src/gstreamer/gstreamer-1.28.10.tar.xz) | LGPL-2.1-or-later | [GStreamer-LGPL-2.1.txt](LICENSES/GStreamer-LGPL-2.1.txt) |
| [GStreamer gst-plugins-base 1.28.10](https://gstreamer.freedesktop.org/src/gst-plugins-base/gst-plugins-base-1.28.10.tar.xz) | LGPL-2.1-or-later | [GStreamer-Base-LGPL-2.1.txt](LICENSES/GStreamer-Base-LGPL-2.1.txt) |
| [GStreamer gst-plugins-good 1.28.10](https://gstreamer.freedesktop.org/src/gst-plugins-good/gst-plugins-good-1.28.10.tar.xz) | LGPL-2.1-or-later | [GStreamer-Good-LGPL-2.1.txt](LICENSES/GStreamer-Good-LGPL-2.1.txt) |

The included build and packaging scripts are provided so recipients can rebuild these libraries and the LGPL components in accordance with their licenses.

## LGPL corresponding source offer

Bucks Labs makes the complete corresponding machine-readable source code available to every recipient of this bundle, free of charge, from the same public release:

**[https://github.com/longbucks/nexus-retro-deps/releases/download/libs-1.0.0/bucks-nexus-retro-libs-1.0.0-sources.tar.xz](https://github.com/longbucks/nexus-retro-deps/releases/download/libs-1.0.0/bucks-nexus-retro-libs-1.0.0-sources.tar.xz)**

This archive contains the exact upstream source for all LGPL/GPL components, as well as the other included components, together with the scripts used to build and package them. You may also copy these scripts from this repository. Bucks Labs will continue to make the corresponding source available for as long as this binary bundle is distributed here. If you have trouble obtaining it, open an [issue](https://github.com/longbucks/nexus-retro-deps/issues).

The LGPL libraries are dynamically linked. You may modify, rebuild, and replace them in accordance with LGPL-2.1 or LGPL-3.0, and use a modified installation with the `WINE_PATH` environment variable in Nexus Retro.

The original [SOURCE-OFFER](SOURCE-OFFER), copied unchanged from the release archives, names the earlier release location where this bundle was first published. The public download above is the identical source archive.

## Rebuilding

The original build was done on an Apple silicon Mac with Xcode command line tools, Rosetta 2, and Homebrew under `/opt/homebrew`. GStreamer requires a newer Bison than the one shipped with macOS. On Intel Macs, Homebrew may be elsewhere; the scripts use absolute `/opt/homebrew` paths.

```bash
xcode-select --install   # if not already installed
brew install cmake ninja pkg-config xz meson bison python
mkdir -p /tmp/nr-oss-bundle/host-tools/bin
ln -sf /opt/homebrew/opt/bison/bin/bison /tmp/nr-oss-bundle/host-tools/bin/bison
python3 -m venv /tmp/nr-oss-bundle/venv
/tmp/nr-oss-bundle/venv/bin/pip install meson==1.13.1
```

Copy the build scripts into the build directory, because the packager copies the build scripts from `WORK_ROOT`:

```bash
git clone https://github.com/longbucks/nexus-retro-deps.git /tmp/nexus-retro-deps
cp /tmp/nexus-retro-deps/build-oss-libs.sh /tmp/nexus-retro-deps/package-oss-libs.py /tmp/nr-oss-bundle/
cd /tmp/nr-oss-bundle
bash ./build-oss-libs.sh all
```

The build downloads and verifies every pinned upstream source archive. To use the published sources instead, extract the source release and copy its `upstream-sources/*` files into `/tmp/nr-oss-bundle/sources/` before building; MoltenVK's official `MoltenVK-1.4.0-macos.tar` binary will still be downloaded. The finished files are written to `/tmp/nr-oss-bundle/out/`. Run `bash ./build-oss-libs.sh package` to repackage an existing build, or use stages `stage1`, `stage2`, and `stage3`.

Set `WORK_ROOT` to use a different directory, and put the scripts in that directory as well. Packaging is deterministic: repackaging the same binaries produces identical archives. Recompiling with a different macOS or Xcode version, or in a different build path, can change the binary checksums.

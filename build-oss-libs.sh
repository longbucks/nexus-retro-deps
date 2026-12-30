#!/usr/bin/env bash
# Reproducible build script for Bucks Labs open-source x86_64 macOS runtime
# libraries used by Nexus Retro with the pinned WS12WineCX24.0.7_7 engine.
#
# Target: x86_64-apple-darwin, MACOSX_DEPLOYMENT_TARGET=10.15
# Zero proprietary components, zero Apple D3DMetal/GPTK, zero GPL-only plugins.
set -euo pipefail

VERSION="${BUNDLE_VERSION:-1.0.0}"
WORK_ROOT="${WORK_ROOT:-/tmp/nr-oss-bundle}"
SRC_DIR="${SRC_DIR:-$WORK_ROOT/sources}"
BUILD_DIR="${BUILD_DIR:-$WORK_ROOT/build}"
PREFIX="${PREFIX:-$WORK_ROOT/stage-prefix}"
OUT_DIR="${OUT_DIR:-$WORK_ROOT/out}"
MESON_BIN="${MESON_BIN:-$WORK_ROOT/venv/bin/meson}"
JOBS="${JOBS:-$(sysctl -n hw.ncpu)}"
SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1767052800}" # 2025-12-30T00:00:00Z (fixed reproducible mtime)

export SOURCE_DATE_EPOCH
export ZERO_AR_DATE=1
export MACOSX_DEPLOYMENT_TARGET="10.15"
export SDKROOT="$(xcrun --sdk macosx --show-sdk-path)"

# Strictly isolate pkg-config and build flags from Homebrew/system third-party libs.
export PKG_CONFIG="/opt/homebrew/bin/pkg-config"
export PKG_CONFIG_LIBDIR="$PREFIX/lib/pkgconfig:$PREFIX/Frameworks/pkgconfig"
export PKG_CONFIG_PATH=""
export PATH="$WORK_ROOT/host-tools/bin:$WORK_ROOT/venv/bin:/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin"

COMMON_ARCH_FLAGS="-arch x86_64 -mmacosx-version-min=10.15 -isysroot $SDKROOT"
export CC="/usr/bin/clang"
export CXX="/usr/bin/clang++"
export OBJC="/usr/bin/clang"
export OBJCXX="/usr/bin/clang++"
export CFLAGS="$COMMON_ARCH_FLAGS -O2 -I$PREFIX/include"
export CXXFLAGS="$COMMON_ARCH_FLAGS -O2 -I$PREFIX/include"
export OBJCFLAGS="$COMMON_ARCH_FLAGS -O2 -I$PREFIX/include"
export LDFLAGS="$COMMON_ARCH_FLAGS -L$PREFIX/lib -L$PREFIX/Frameworks -Wl,-headerpad_max_install_names"

mkdir -p "$SRC_DIR" "$BUILD_DIR" "$PREFIX/lib" "$PREFIX/include" "$PREFIX/Frameworks" "$OUT_DIR"

# Pinned upstream sources: filename|sha256|url
SOURCES=(
  "libinotify-kqueue-20240724.tar.gz|120398ff95336d04f3ce7ac820e0490059625976264100dcc9af9d11e992b0ca|https://github.com/libinotify-kqueue/libinotify-kqueue/archive/refs/tags/20240724.tar.gz"
  "zlib-1.3.1.tar.xz|38ef96b8dfe510d42707d9c781877914792541133e1870841463bfa73f883e32|https://github.com/madler/zlib/releases/download/v1.3.1/zlib-1.3.1.tar.xz"
  "bzip2-1.0.8.tar.gz|ab5a03176ee106d3f0fa90e381da478ddae405918153cca248e682cd0c4a2269|https://sourceware.org/pub/bzip2/bzip2-1.0.8.tar.gz"
  "libpng-1.6.50.tar.gz|71158e53cfdf2877bc99bcab33641d78df3f48e6e0daad030afe9cb8c031aa46|https://github.com/pnggroup/libpng/archive/refs/tags/v1.6.50.tar.gz"
  "brotli-1.2.1.tar.gz|98d35d11a78dc453aebb7d10c3748f3f73ff78c8267c0dc697b8631f67bf7e8f|https://github.com/google/brotli/archive/refs/tags/v1.2.1.tar.gz"
  "freetype-2.14.3.tar.xz|36bc4f1cc413335368ee656c42afca65c5a3987e8768cc28cf11ba775e785a5f|https://download.savannah.gnu.org/releases/freetype/freetype-2.14.3.tar.xz"
  "libiconv-1.18.tar.gz|3b08f5f4f9b4eb82f151a7040bfd6fe6c6fb922efe4b1659c66ea933276965e8|https://ftp.gnu.org/gnu/libiconv/libiconv-1.18.tar.gz"
  "gettext-0.25.1.tar.xz|2c8294be238f03fb3fa65b8051057e5b68167f3e21f08008070cf40a7051ba22|https://ftp.gnu.org/gnu/gettext/gettext-0.25.1.tar.xz"
  "gmp-6.3.0.tar.xz|a3c2b80201b89e68616f4ad30bc66aee4927c3ce50e33929ca819d5c43538898|https://ftp.gnu.org/gnu/gmp/gmp-6.3.0.tar.xz"
  "nettle-3.10.2.tar.gz|fe9ff51cb1f2abb5e65a6b8c10a92da0ab5ab6eaf26e7fc2b675c45f1fb519b5|https://ftp.gnu.org/gnu/nettle/nettle-3.10.2.tar.gz"
  "libtasn1-4.20.0.tar.gz|92e0e3bd4c02d4aeee76036b2ddd83f0c732ba4cda5cb71d583272b23587a76c|https://ftp.gnu.org/gnu/libtasn1/libtasn1-4.20.0.tar.gz"
  "libunistring-1.3.tar.xz|f245786c831d25150f3dfb4317cda1acc5e3f79a5da4ad073ddca58886569527|https://ftp.gnu.org/gnu/libunistring/libunistring-1.3.tar.xz"
  "libidn2-2.3.8.tar.gz|f557911bf6171621e1f72ff35f5b1825bb35b52ed45325dcdee931e5d3c0787a|https://ftp.gnu.org/gnu/libidn/libidn2-2.3.8.tar.gz"
  "gnutls-3.8.14.tar.xz|7e2d258071f5db9620aa7ff34259331d004f7beafa3eb18560cfaf60acfbf02a|https://www.gnupg.org/ftp/gcrypt/gnutls/v3.8/gnutls-3.8.14.tar.xz"
  "SDL2-2.32.10.tar.gz|5f5993c530f084535c65a6879e9b26ad441169b3e25d789d83287040a9ca5165|https://github.com/libsdl-org/SDL/releases/download/release-2.32.10/SDL2-2.32.10.tar.gz"
  "MoltenVK-1.4.0-macos.tar|f4feaf6a4988352de8e6d49874ccc1cd6a45021e3cb476e8531bef7ecc73e93a|https://github.com/KhronosGroup/MoltenVK/releases/download/v1.4.0/MoltenVK-macos.tar"
  "MoltenVK-1.4.0-src.tar.gz|fc74aef926ee3cd473fe260a93819c09fdc939bff669271a587e9ebaa43d4306|https://github.com/KhronosGroup/MoltenVK/archive/refs/tags/v1.4.0.tar.gz"
  "libffi-3.4.8.tar.gz|bc9842a18898bfacb0ed1252c4febcc7e78fa139fd27fdc7a3e30d9d9356119b|https://github.com/libffi/libffi/releases/download/v3.4.8/libffi-3.4.8.tar.gz"
  "pcre2-10.50.tar.bz2|7fab184d17d8f24f52deb4eb3782af7484541913cbc75295c5d292b1cf9e1a1d|https://github.com/PCRE2Project/pcre2/releases/download/pcre2-10.50/pcre2-10.50.tar.bz2"
  "glib-2.84.4.tar.xz|8a9ea10943c36fc117e253f80c91e477b673525ae45762942858aef57631bb90|https://download.gnome.org/sources/glib/2.84/glib-2.84.4.tar.xz"
  "gstreamer-1.28.10.tar.xz|041320e1889a998af84084546dbc4028d977727c4b9e247e67b6716dc0e597f8|https://gstreamer.freedesktop.org/src/gstreamer/gstreamer-1.28.10.tar.xz"
  "gst-plugins-base-1.28.10.tar.xz|b8794b37bf24ab961444a32e4584d80718ef46f6172b5894a1cff472703520ab|https://gstreamer.freedesktop.org/src/gst-plugins-base/gst-plugins-base-1.28.10.tar.xz"
  "gst-plugins-good-1.28.10.tar.xz|1d5b4eadb355abebc73007431040802697331f50800b301369dcdbe1435ecd80|https://gstreamer.freedesktop.org/src/gst-plugins-good/gst-plugins-good-1.28.10.tar.xz"
)

verify_sources() {
  echo "==> Verifying all pinned upstream sources..."
  for entry in "${SOURCES[@]}"; do
    IFS='|' read -r fn expected url <<< "$entry"
    local path="$SRC_DIR/$fn"
    if [ ! -f "$path" ]; then
      echo "Downloading $fn ..."
      curl -fsSL -o "${path}.part" "$url"
      mv "${path}.part" "$path"
    fi
    local actual
    actual="$(shasum -a 256 "$path" | awk '{print $1}')"
    if [ "$actual" != "$expected" ]; then
      echo "ERROR: SHA-256 mismatch for $fn: expected $expected, got $actual" >&2
      exit 1
    fi
  done
  echo "    All ${#SOURCES[@]} upstream sources verified."
}

extract_src() {
  local fn="$1"
  local subdir="$2"
  rm -rf "$BUILD_DIR/$subdir"
  tar -xf "$SRC_DIR/$fn" -C "$BUILD_DIR"
}

run_x86() {
  arch -x86_64 "$@"
}

stamp_done() {
  mkdir -p "$BUILD_DIR/.stamps"
  touch "$BUILD_DIR/.stamps/$1"
}

is_done() {
  [ -f "$BUILD_DIR/.stamps/$1" ]
}

build_libinotify() {
  is_done libinotify && return 0
  echo "==> Building libinotify-kqueue 20240724..."
  extract_src libinotify-kqueue-20240724.tar.gz libinotify-kqueue-20240724
  local d="$BUILD_DIR/libinotify-kqueue-20240724"
  cat > "$d/config.h" << 'EOF'
#define BUILD_LIBRARY 1
#define FLEXIBLE_ARRAY_MEMBER /**/
#define HAVE_STDINT_H 1
#define HAVE_STDBOOL_H 1
#define HAVE__BOOL 1
#define HAVE_PTHREAD 1
#define HAVE_ATFUNCS 1
#define HAVE_OPENAT 1
#define HAVE_FDOPENDIR 1
#define HAVE_FSTATAT 1
#define HAVE_STDATOMIC_H 1
#define HAVE_SYS_EVENT_H 1
#define HAVE_KQUEUE 1
#define HAVE_KEVENT 1
#define HAVE_O_SYMLINK 1
#define HAVE_O_EVTONLY 1
#define HAVE_DIRFD 1
#define HAVE_STRUCT_DIRENT_D_TYPE 1
#define HAVE_NOTE_REVOKE 1
#define HAVE_NOTE_EXTEND 1
#define HAVE_NOTE_ATTRIB 1
#define HAVE_NOTE_LINK 1
#define HAVE_NOTE_RENAME 1
#define HAVE_NOTE_DELETE 1
#define HAVE_NOTE_WRITE 1
#define READDIR_DOES_OPENDIR 1
#define _DARWIN_C_SOURCE 1
EOF
  local objs=()
  for src in utils.c dep-list.c event-queue.c inotify-watch.c watch-set.c watch.c worker-thread.c worker.c controller.c compat/fdclosedir.c; do
    if [ -f "$d/$src" ]; then
      local obj="${d}/${src%.c}.o"
      $CC $CFLAGS -DNDEBUG -DHAVE_CONFIG_H -I"$d" -fPIC -c "$d/$src" -o "$obj"
      objs+=("$obj")
    fi
  done
  # Export list for macOS ld requires leading underscores
  sed 's/^/_/' "$d/libinotify.sym" > "$d/libinotify.exported"
  $CC $LDFLAGS -dynamiclib \
    -install_name "@rpath/libinotify.0.dylib" \
    -compatibility_version 1.0.0 -current_version 1.0.0 \
    -exported_symbols_list "$d/libinotify.exported" \
    "${objs[@]}" -lpthread -o "$PREFIX/lib/libinotify.0.dylib"
  ln -sf libinotify.0.dylib "$PREFIX/lib/libinotify.dylib"
  mkdir -p "$PREFIX/include/sys"
  cp "$d/sys/inotify.h" "$PREFIX/include/sys/inotify.h"
  stamp_done libinotify
}

build_zlib() {
  is_done zlib && return 0
  echo "==> Building zlib 1.3.1..."
  extract_src zlib-1.3.1.tar.xz zlib-1.3.1
  local d="$BUILD_DIR/zlib-1.3.1"
  (
    cd "$d"
    run_x86 ./configure --prefix="$PREFIX" --shared
    make -j"$JOBS"
    make install
    rm -f "$PREFIX/lib/libz.a"
  )
  stamp_done zlib
}

build_bzip2() {
  is_done bzip2 && return 0
  echo "==> Building bzip2 1.0.8..."
  extract_src bzip2-1.0.8.tar.gz bzip2-1.0.8
  local d="$BUILD_DIR/bzip2-1.0.8"
  (
    cd "$d"
    local objs=()
    for src in blocksort.c huffman.c crctable.c randtable.c compress.c decompress.c bzlib.c; do
      $CC $CFLAGS -fPIC -D_FILE_OFFSET_BITS=64 -c "$src" -o "${src%.c}.o"
      objs+=("${src%.c}.o")
    done
    $CC $LDFLAGS -dynamiclib \
      -install_name "@rpath/libbz2.1.0.dylib" \
      -compatibility_version 1.0.0 -current_version 1.0.8 \
      "${objs[@]}" -o "$PREFIX/lib/libbz2.1.0.8.dylib"
    ln -sf libbz2.1.0.8.dylib "$PREFIX/lib/libbz2.1.0.dylib"
    ln -sf libbz2.1.0.8.dylib "$PREFIX/lib/libbz2.1.dylib"
    ln -sf libbz2.1.0.8.dylib "$PREFIX/lib/libbz2.dylib"
    cp bzlib.h "$PREFIX/include/"
    mkdir -p "$PREFIX/lib/pkgconfig"
    cat > "$PREFIX/lib/pkgconfig/bzip2.pc" << EOF
prefix=$PREFIX
exec_prefix=\${prefix}
libdir=\${exec_prefix}/lib
includedir=\${prefix}/include

Name: bzip2
Description: Lossless, block-sorting data compression
Version: 1.0.8
Libs: -L\${libdir} -lbz2
Cflags: -I\${includedir}
EOF
  )
  stamp_done bzip2
}

build_brotli() {
  is_done brotli && return 0
  echo "==> Building brotli 1.2.1..."
  extract_src brotli-1.2.1.tar.gz brotli-1.2.1
  local d="$BUILD_DIR/brotli-1.2.1"
  cmake -S "$d" -B "$d/build" -G Ninja \
    -DCMAKE_MAKE_PROGRAM=/opt/homebrew/bin/ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX="$PREFIX" \
    -DCMAKE_OSX_ARCHITECTURES=x86_64 \
    -DCMAKE_OSX_DEPLOYMENT_TARGET=10.15 \
    -DCMAKE_IGNORE_PREFIX_PATH="/opt/homebrew;/usr/local" \
    -DCMAKE_FIND_USE_SYSTEM_ENVIRONMENT_PATH=OFF \
    -DBUILD_SHARED_LIBS=ON \
    -DBROTLI_DISABLE_TESTS=ON \
    -DBROTLI_BUILD_TOOLS=OFF \
    -DCMAKE_INSTALL_NAME_DIR="@rpath"
  cmake --build "$d/build" -j"$JOBS"
  cmake --install "$d/build"
  stamp_done brotli
}

build_libpng() {
  is_done libpng && return 0
  echo "==> Building libpng 1.6.50..."
  extract_src libpng-1.6.50.tar.gz libpng-1.6.50
  local d="$BUILD_DIR/libpng-1.6.50"
  cmake -S "$d" -B "$d/build" -G Ninja \
    -DCMAKE_MAKE_PROGRAM=/opt/homebrew/bin/ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX="$PREFIX" \
    -DCMAKE_PREFIX_PATH="$PREFIX" \
    -DCMAKE_OSX_ARCHITECTURES=x86_64 \
    -DCMAKE_OSX_DEPLOYMENT_TARGET=10.15 \
    -DCMAKE_IGNORE_PREFIX_PATH="/opt/homebrew;/usr/local" \
    -DCMAKE_FIND_USE_SYSTEM_ENVIRONMENT_PATH=OFF \
    -DZLIB_ROOT="$PREFIX" \
    -DZLIB_INCLUDE_DIR="$PREFIX/include" \
    -DZLIB_LIBRARY="$PREFIX/lib/libz.dylib" \
    -DPNG_SHARED=ON \
    -DPNG_STATIC=OFF \
    -DPNG_TESTS=OFF \
    -DPNG_TOOLS=OFF \
    -DCMAKE_INSTALL_NAME_DIR="@rpath"
  cmake --build "$d/build" -j"$JOBS"
  cmake --install "$d/build"
  stamp_done libpng
}

build_freetype() {
  is_done freetype && return 0
  echo "==> Building freetype 2.14.3..."
  extract_src freetype-2.14.3.tar.xz freetype-2.14.3
  local d="$BUILD_DIR/freetype-2.14.3"
  cmake -S "$d" -B "$d/build" -G Ninja \
    -DCMAKE_MAKE_PROGRAM=/opt/homebrew/bin/ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX="$PREFIX" \
    -DCMAKE_PREFIX_PATH="$PREFIX" \
    -DCMAKE_OSX_ARCHITECTURES=x86_64 \
    -DCMAKE_OSX_DEPLOYMENT_TARGET=10.15 \
    -DCMAKE_IGNORE_PREFIX_PATH="/opt/homebrew;/usr/local" \
    -DCMAKE_FIND_USE_SYSTEM_ENVIRONMENT_PATH=OFF \
    -DBUILD_SHARED_LIBS=ON \
    -DFT_REQUIRE_ZLIB=ON \
    -DFT_REQUIRE_BZIP2=ON \
    -DFT_REQUIRE_PNG=ON \
    -DFT_REQUIRE_BROTLI=ON \
    -DFT_DISABLE_HARFBUZZ=ON \
    -DZLIB_INCLUDE_DIR="$PREFIX/include" \
    -DZLIB_LIBRARY="$PREFIX/lib/libz.dylib" \
    -DBZIP2_INCLUDE_DIR="$PREFIX/include" \
    -DBZIP2_LIBRARY_RELEASE="$PREFIX/lib/libbz2.dylib" \
    -DBZIP2_LIBRARIES="$PREFIX/lib/libbz2.dylib" \
    -DPNG_PNG_INCLUDE_DIR="$PREFIX/include" \
    -DPNG_LIBRARY="$PREFIX/lib/libpng16.dylib" \
    -DBROTLIDEC_INCLUDE_DIRS="$PREFIX/include" \
    -DBROTLIDEC_LIBRARIES="$PREFIX/lib/libbrotlidec.dylib" \
    -DCMAKE_INSTALL_NAME_DIR="@rpath"
  cmake --build "$d/build" -j"$JOBS"
  cmake --install "$d/build"
  stamp_done freetype
}

build_libiconv() {
  is_done libiconv && return 0
  echo "==> Building libiconv 1.18..."
  extract_src libiconv-1.18.tar.gz libiconv-1.18
  local d="$BUILD_DIR/libiconv-1.18"
  (
    cd "$d"
    run_x86 ./configure --prefix="$PREFIX" --host=x86_64-apple-darwin \
      --enable-shared --disable-static --enable-extra-encodings --disable-nls
    make -j"$JOBS"
    make install
  )
  stamp_done libiconv
}

build_gettext() {
  is_done gettext && return 0
  echo "==> Building gettext-runtime 0.25.1 (libintl)..."
  extract_src gettext-0.25.1.tar.xz gettext-0.25.1
  local d="$BUILD_DIR/gettext-0.25.1/gettext-runtime"
  (
    cd "$d"
    run_x86 ./configure --prefix="$PREFIX" --host=x86_64-apple-darwin \
      --enable-shared --disable-static --disable-java --disable-csharp --disable-c++ \
      --with-libiconv-prefix="$PREFIX" --with-included-gettext
    make -j"$JOBS"
    make install
  )
  stamp_done gettext
}

build_libffi() {
  is_done libffi && return 0
  echo "==> Building libffi 3.4.8..."
  extract_src libffi-3.4.8.tar.gz libffi-3.4.8
  local d="$BUILD_DIR/libffi-3.4.8"
  (
    cd "$d"
    run_x86 ./configure --prefix="$PREFIX" --host=x86_64-apple-darwin \
      --enable-shared --disable-static --disable-docs
    make -j"$JOBS"
    make install
  )
  stamp_done libffi
}

build_pcre2() {
  is_done pcre2 && return 0
  echo "==> Building pcre2 10.50..."
  extract_src pcre2-10.50.tar.bz2 pcre2-10.50
  local d="$BUILD_DIR/pcre2-10.50"
  (
    cd "$d"
    run_x86 ./configure --prefix="$PREFIX" --host=x86_64-apple-darwin \
      --enable-shared --disable-static --enable-pcre2-8 --disable-pcre2-16 --disable-pcre2-32 \
      --enable-unicode --enable-jit --disable-pcre2grep-libz --disable-pcre2grep-libbz2 --disable-pcre2test-libreadline
    make -j"$JOBS"
    make install
  )
  stamp_done pcre2
}

build_sdl2() {
  is_done sdl2 && return 0
  echo "==> Building SDL2 2.32.10..."
  extract_src SDL2-2.32.10.tar.gz SDL2-2.32.10
  local d="$BUILD_DIR/SDL2-2.32.10"
  cmake -S "$d" -B "$d/build" -G Ninja \
    -DCMAKE_MAKE_PROGRAM=/opt/homebrew/bin/ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX="$PREFIX" \
    -DCMAKE_OSX_ARCHITECTURES=x86_64 \
    -DCMAKE_OSX_DEPLOYMENT_TARGET=10.15 \
    -DCMAKE_IGNORE_PREFIX_PATH="/opt/homebrew;/usr/local" \
    -DCMAKE_FIND_USE_SYSTEM_ENVIRONMENT_PATH=OFF \
    -DSDL_SHARED=ON \
    -DSDL_STATIC=OFF \
    -DSDL_TEST=OFF \
    -DCMAKE_INSTALL_NAME_DIR="@rpath"
  cmake --build "$d/build" -j"$JOBS"
  cmake --install "$d/build"
  stamp_done sdl2
}

extract_moltenvk() {
  is_done moltenvk && return 0
  echo "==> Extracting x86_64 slice from official Khronos MoltenVK 1.4.0..."
  rm -rf "$BUILD_DIR/MoltenVK-1.4.0"
  mkdir -p "$BUILD_DIR/MoltenVK-1.4.0"
  tar -xf "$SRC_DIR/MoltenVK-1.4.0-macos.tar" -C "$BUILD_DIR/MoltenVK-1.4.0" \
    MoltenVK/LICENSE \
    MoltenVK/MoltenVK/dynamic/dylib/macOS/libMoltenVK.dylib \
    MoltenVK/MoltenVK/dynamic/dylib/macOS/MoltenVK_icd.json
  lipo -thin x86_64 \
    "$BUILD_DIR/MoltenVK-1.4.0/MoltenVK/MoltenVK/dynamic/dylib/macOS/libMoltenVK.dylib" \
    -output "$PREFIX/lib/libMoltenVK.dylib"
  chmod 755 "$PREFIX/lib/libMoltenVK.dylib"
  stamp_done moltenvk
}

build_gmp() {
  is_done gmp && return 0
  echo "==> Building gmp 6.3.0..."
  extract_src gmp-6.3.0.tar.xz gmp-6.3.0
  local d="$BUILD_DIR/gmp-6.3.0"
  (
    cd "$d"
    # Use core2 generic x86_64 ABI so Rosetta 2 / any x86_64 CPU runs cleanly
    run_x86 ./configure --prefix="$PREFIX" --host=core2-apple-darwin --build=core2-apple-darwin \
      --enable-shared --disable-static --disable-cxx ABI=64
    make -j"$JOBS"
    make install
  )
  stamp_done gmp
}

build_nettle() {
  is_done nettle && return 0
  echo "==> Building nettle 3.10.2..."
  extract_src nettle-3.10.2.tar.gz nettle-3.10.2
  local d="$BUILD_DIR/nettle-3.10.2"
  (
    cd "$d"
    run_x86 ./configure --prefix="$PREFIX" --host=x86_64-apple-darwin \
      --enable-shared --disable-static --disable-documentation --disable-openssl \
      --with-include-path="$PREFIX/include" --with-lib-path="$PREFIX/lib"
    make -j"$JOBS"
    make install
  )
  stamp_done nettle
}

build_libtasn1() {
  is_done libtasn1 && return 0
  echo "==> Building libtasn1 4.20.0..."
  extract_src libtasn1-4.20.0.tar.gz libtasn1-4.20.0
  local d="$BUILD_DIR/libtasn1-4.20.0"
  (
    cd "$d"
    run_x86 ./configure --prefix="$PREFIX" --host=x86_64-apple-darwin \
      --enable-shared --disable-static --disable-doc
    make -j"$JOBS"
    make install
  )
  stamp_done libtasn1
}

build_libunistring() {
  is_done libunistring && return 0
  echo "==> Building libunistring 1.3..."
  extract_src libunistring-1.3.tar.xz libunistring-1.3
  local d="$BUILD_DIR/libunistring-1.3"
  (
    cd "$d"
    run_x86 ./configure --prefix="$PREFIX" --host=x86_64-apple-darwin \
      --enable-shared --disable-static --with-libiconv-prefix="$PREFIX"
    make -j"$JOBS"
    make install
  )
  stamp_done libunistring
}

build_libidn2() {
  is_done libidn2 && return 0
  echo "==> Building libidn2 2.3.8..."
  extract_src libidn2-2.3.8.tar.gz libidn2-2.3.8
  local d="$BUILD_DIR/libidn2-2.3.8"
  (
    cd "$d"
    run_x86 ./configure --prefix="$PREFIX" --host=x86_64-apple-darwin \
      --enable-shared --disable-static --disable-doc \
      --with-libiconv-prefix="$PREFIX" --with-libintl-prefix="$PREFIX" --with-libunistring-prefix="$PREFIX"
    make -j"$JOBS"
    make install
  )
  stamp_done libidn2
}

build_gnutls() {
  is_done gnutls && return 0
  echo "==> Building gnutls 3.8.14..."
  extract_src gnutls-3.8.14.tar.xz gnutls-3.8.14
  local d="$BUILD_DIR/gnutls-3.8.14"
  (
    cd "$d"
    run_x86 ./configure --prefix="$PREFIX" --host=x86_64-apple-darwin \
      --enable-shared --disable-static \
      --disable-doc --disable-manpages --disable-tests --disable-tools --disable-cxx --disable-guile \
      --disable-openssl-compatibility \
      --without-p11-kit --without-tpm --without-tpm2 --without-brotli --without-zstd \
      --with-zlib --with-idn \
      --with-libiconv-prefix="$PREFIX" --with-libintl-prefix="$PREFIX" --with-libunistring-prefix="$PREFIX"
    make -j"$JOBS"
    make install
  )
  stamp_done gnutls
}

build_glib() {
  is_done glib && return 0
  echo "==> Building glib 2.84.4..."
  extract_src glib-2.84.4.tar.xz glib-2.84.4
  local d="$BUILD_DIR/glib-2.84.4"
  run_x86 "$MESON_BIN" setup "$d/build" "$d" \
    --prefix="$PREFIX" \
    --libdir="lib" \
    --buildtype=release \
    --default-library=shared \
    -Dtests=false \
    -Dintrospection=disabled \
    -Dman-pages=disabled \
    -Ddtrace=disabled \
    -Dsystemtap=disabled \
    -Dlibmount=disabled \
    -Dselinux=disabled \
    -Dnls=disabled \
    -Dlibelf=disabled \
    -Ddocumentation=false
  ninja -C "$d/build" -j"$JOBS"
  ninja -C "$d/build" install
  stamp_done glib
}

build_gstreamer() {
  is_done gstreamer && return 0
  echo "==> Building gstreamer 1.28.10..."
  extract_src gstreamer-1.28.10.tar.xz gstreamer-1.28.10
  local d="$BUILD_DIR/gstreamer-1.28.10"
  # Configure with libdir=Frameworks and libexecdir=Frameworks so GStreamer's
  # built-in macOS dladdr() relocatability resolves:
  #   plugins -> <Frameworks>/gstreamer-1.0/
  #   scanner -> <Frameworks>/../Frameworks/gstreamer-1.0/gst-plugin-scanner
  run_x86 "$MESON_BIN" setup "$d/build" "$d" \
    --prefix="$PREFIX" \
    --libdir="Frameworks" \
    --libexecdir="Frameworks" \
    --buildtype=release \
    --default-library=shared \
    -Dauto_features=disabled \
    -Dcoretracers=disabled \
    -Dtools=enabled \
    -Dtests=disabled \
    -Dexamples=disabled \
    -Dbenchmarks=disabled \
    -Ddoc=disabled \
    -Dnls=disabled \
    -Dintrospection=disabled \
    -Dptp-helper=disabled \
    -Dbash-completion=disabled \
    -Dpackage-name="Bucks Labs Nexus Retro GStreamer 1.28.10" \
    -Dpackage-origin="https://github.com/longbucks/nexus-retro"
  ninja -C "$d/build" -j"$JOBS"
  ninja -C "$d/build" install
  stamp_done gstreamer
}

build_gst_plugins_base() {
  is_done gst_plugins_base && return 0
  echo "==> Building gst-plugins-base 1.28.10..."
  extract_src gst-plugins-base-1.28.10.tar.xz gst-plugins-base-1.28.10
  local d="$BUILD_DIR/gst-plugins-base-1.28.10"
  run_x86 "$MESON_BIN" setup "$d/build" "$d" \
    --prefix="$PREFIX" \
    --libdir="Frameworks" \
    --libexecdir="Frameworks" \
    --buildtype=release \
    --default-library=shared \
    -Dauto_features=disabled \
    -Dapp=enabled \
    -Daudioconvert=enabled \
    -Daudiomixer=enabled \
    -Daudiorate=enabled \
    -Daudioresample=enabled \
    -Daudiotestsrc=enabled \
    -Dcompositor=enabled \
    -Dencoding=enabled \
    -Dgio=enabled \
    -Doverlaycomposition=enabled \
    -Dpbtypes=enabled \
    -Dplayback=enabled \
    -Drawparse=enabled \
    -Dsubparse=enabled \
    -Dtypefind=enabled \
    -Dvideoconvertscale=enabled \
    -Dvideorate=enabled \
    -Dvideotestsrc=enabled \
    -Dvolume=enabled \
    -Dtools=disabled \
    -Dtests=disabled \
    -Dexamples=disabled \
    -Ddoc=disabled \
    -Dnls=disabled \
    -Dintrospection=disabled \
    -Dorc=disabled \
    -Dgl=disabled \
    -Dpackage-name="Bucks Labs Nexus Retro GStreamer Base 1.28.10" \
    -Dpackage-origin="https://github.com/longbucks/nexus-retro"
  ninja -C "$d/build" -j"$JOBS"
  ninja -C "$d/build" install
  stamp_done gst_plugins_base
}

build_gst_plugins_good() {
  is_done gst_plugins_good && return 0
  echo "==> Building gst-plugins-good 1.28.10..."
  extract_src gst-plugins-good-1.28.10.tar.xz gst-plugins-good-1.28.10
  local d="$BUILD_DIR/gst-plugins-good-1.28.10"
  run_x86 "$MESON_BIN" setup "$d/build" "$d" \
    --prefix="$PREFIX" \
    --libdir="Frameworks" \
    --libexecdir="Frameworks" \
    --buildtype=release \
    --default-library=shared \
    -Dauto_features=disabled \
    -Dlaw=enabled \
    -Dapetag=enabled \
    -Daudiofx=enabled \
    -Daudioparsers=enabled \
    -Dauparse=enabled \
    -Dautodetect=enabled \
    -Davi=enabled \
    -Ddeinterlace=enabled \
    -Dflv=enabled \
    -Dflx=enabled \
    -Dicydemux=enabled \
    -Did3demux=enabled \
    -Disomp4=enabled \
    -Dmatroska=enabled \
    -Dmultifile=enabled \
    -Dosxaudio=enabled \
    -Dosxvideo=enabled \
    -Dpng=enabled \
    -Dreplaygain=enabled \
    -Drtp=enabled \
    -Drtpmanager=enabled \
    -Drtsp=enabled \
    -Dudp=enabled \
    -Dvideobox=enabled \
    -Dvideocrop=enabled \
    -Dvideofilter=enabled \
    -Dvideomixer=enabled \
    -Dwavenc=enabled \
    -Dwavparse=enabled \
    -Dbz2=enabled \
    -Dtests=disabled \
    -Dexamples=disabled \
    -Ddoc=disabled \
    -Dnls=disabled \
    -Dorc=disabled \
    -Dpackage-name="Bucks Labs Nexus Retro GStreamer Good 1.28.10" \
    -Dpackage-origin="https://github.com/longbucks/nexus-retro"
  ninja -C "$d/build" -j"$JOBS"
  ninja -C "$d/build" install
  stamp_done gst_plugins_good
}

STAGE="${1:-all}"
verify_sources

case "$STAGE" in
  stage1)
    build_libinotify
    build_zlib
    build_bzip2
    build_brotli
    build_libpng
    build_freetype
    build_libiconv
    build_gettext
    build_libffi
    build_pcre2
    build_sdl2
    extract_moltenvk
    ;;
  stage2)
    build_gmp
    build_nettle
    build_libtasn1
    build_libunistring
    build_libidn2
    build_gnutls
    ;;
  stage3)
    build_glib
    build_gstreamer
    build_gst_plugins_base
    build_gst_plugins_good
    ;;
  all)
    build_libinotify
    build_zlib
    build_bzip2
    build_brotli
    build_libpng
    build_freetype
    build_libiconv
    build_gettext
    build_libffi
    build_pcre2
    build_sdl2
    extract_moltenvk
    build_gmp
    build_nettle
    build_libtasn1
    build_libunistring
    build_libidn2
    build_gnutls
    build_glib
    build_gstreamer
    build_gst_plugins_base
    build_gst_plugins_good
    python3 "$(dirname "$0")/package-oss-libs.py"
    ;;
  package)
    python3 "$(dirname "$0")/package-oss-libs.py"
    ;;
  *)
    echo "Unknown stage: $STAGE" >&2
    exit 1
    ;;
esac

echo "==> Build stage '$STAGE' complete!"

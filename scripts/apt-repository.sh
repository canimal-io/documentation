#!/bin/sh
# Make the apt repository of the canimal tool, on Debian or Ubuntu with jq. The packages hold the
# published static Linux binaries.
#   scripts/apt-repository.sh build <new folder>   the packages and the unsigned index
#   scripts/apt-repository.sh sign <folder>        sign it with the private key in APT_SIGNING_KEY
set -eu
umask 022
cd "$(dirname "$0")/.."
out=$2

if [ "$1" = sign ]; then
  : "${APT_SIGNING_KEY:?set it to the armored private key}"
  GNUPGHOME=$(mktemp -d)
  export GNUPGHOME
  trap 'gpgconf --kill gpg-agent; rm -rf "$GNUPGHOME"' EXIT
  printf '%s\n' "$APT_SIGNING_KEY" | gpg --batch --quiet --import
  gpg --batch --armor --export > "$out/canimal.asc"
  gpg --batch --clearsign --output "$out/InRelease" "$out/Release"
  gpg --batch --quiet --verify "$out/InRelease"
  rm "$out/Release"
  exit
fi
[ "$1" = build ]

mkdir "$out"
mkdir -p "$out/by-hash/SHA256"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

# Oldest first. Versions before 1.0.0 have no arm64 build and are left out.
jq -r '.releases
  | map(select(.channel == "stable" and any(.canimal.others[]?; .platform == "linux-arm64")))
  | sort_by(.version | split(".") | map(tonumber))[] | "\(.version) \(.date)"' \
  src/data/firmware/can-usb.json > "$tmp/versions"

while read -r version date; do
  for arch in amd64 arm64; do
    case $arch in amd64) binary=canimal-linux-x86_64 ;; arm64) binary=canimal-linux-arm64 ;; esac
    root=$tmp/$version-$arch
    deb=canimal_${version}_$arch.deb
    mkdir -p "$root/DEBIAN"
    install -D -m 755 "public/firmware/can-usb/$version/$binary" "$root/usr/bin/canimal"
    install -D -m 644 /dev/stdin "$root/usr/share/doc/canimal/copyright" <<EOF
canimal, Copyright Canimal Systems 2026

canimal --licenses shows the licenses of the software it includes.
EOF
    cat > "$root/DEBIAN/control" <<EOF
Package: canimal
Version: $version
Architecture: $arch
Maintainer: Canimal Systems <hello@canimal.io>
Installed-Size: $(($(stat -c %s "$root/usr/bin/canimal") / 1024))
Depends: dfu-util, curl
Section: utils
Priority: optional
Homepage: https://docs.canimal.io/products/can_to_usb/canimal_tool/
Description: command-line tool and MCP server for the Canimal CAN-USB
 Finds the CAN-USB, sets it up, captures, decodes and sends CAN frames, tests
 parts and updates the firmware.
EOF
    # The same binary gives the same package in every deploy.
    SOURCE_DATE_EPOCH=$(date -u -d "$date" +%s) DPKG_DEB_THREADS_MAX=1 \
      dpkg-deb --root-owner-group -Zxz --build "$root" "$out/$deb" > /dev/null
    {
      dpkg-deb --field "$out/$deb"
      echo "Filename: $deb"
      echo "Size: $(stat -c %s "$out/$deb")"
      echo "SHA256: $(sha256sum < "$out/$deb" | cut -d ' ' -f 1)"
      echo
    } >> "$out/Packages"
  done
  # Also keeps the index as it was at each earlier release, for a computer that still has the
  # previous InRelease during a deploy.
  index=$(sha256sum < "$out/Packages" | cut -d ' ' -f 1)
  cp "$out/Packages" "$out/by-hash/SHA256/$index"
done < "$tmp/versions"

cat > "$out/Release" <<EOF
Origin: Canimal Systems
Label: canimal
Date: $(LC_ALL=C date -u '+%a, %d %b %Y %H:%M:%S UTC')
Architectures: amd64 arm64
Acquire-By-Hash: yes
SHA256:
 $index $(stat -c %s "$out/Packages") Packages
EOF

cat > "$out/canimal.sources" <<EOF
Types: deb
URIs: https://docs.canimal.io/apt
Suites: /
Signed-By: /etc/apt/keyrings/canimal.asc
EOF
echo "apt repository: $(wc -l < "$tmp/versions") versions, $(du -sh "$out" | cut -f 1)"

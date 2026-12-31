#!/bin/sh
# Make the apt repository with a throwaway key, then install, upgrade and try to tamper with it in
# clean containers. Needs Docker: tests/apt.sh linux/amd64 debian:12 ubuntu:24.04
set -eu
cd "$(dirname "$0")/.."
platform=$1
shift
work=$(mktemp -d)
net=canimal-apt-$$
trap 'docker rm -f $net >/dev/null 2>&1; docker network rm $net >/dev/null 2>&1; rm -rf "$work"' EXIT

docker run --rm -i -v "$PWD:/site:ro" -v "$work:/work" ubuntu:24.04 sh -eu <<'EOF'
(apt-get update && apt-get install -y jq gpg gpg-agent) > /dev/null 2>&1
key() {
  export GNUPGHOME=$(mktemp -d)
  gpg --batch --quiet --passphrase '' --quick-gen-key "Throwaway test key $1" ed25519 sign never 2> /dev/null
}
key 1
/site/scripts/apt-repository.sh build /work/apt
if APT_SIGNING_KEY='' /site/scripts/apt-repository.sh sign /work/apt 2> /dev/null; then echo 'FAIL: signed without a key'; exit 1; fi
APT_SIGNING_KEY=$(gpg --batch --armor --export-secret-keys) /site/scripts/apt-repository.sh sign /work/apt
key 2
gpg --armor --export > /work/other-key.asc
cd /work
for part in InRelease Packages deb; do cp -r apt "tampered-$part"; done
sed -i 's/^Label: canimal/Label: changed/' tampered-InRelease/InRelease
sed -i 's/^Depends: dfu-util/Depends: dfu-utix/' tampered-Packages/Packages tampered-Packages/by-hash/SHA256/*
for deb in tampered-deb/*.deb; do printf x | dd of="$deb" bs=1 seek=5000 conv=notrunc 2> /dev/null; done
chmod -R a+rwX /work
EOF

docker network create "$net" > /dev/null
docker run -d --name "$net" --network "$net" --network-alias web -v "$work:/www:ro" busybox httpd -f -h /www > /dev/null

for image; do
  echo "== $image $platform"
  docker run --rm -i --platform "$platform" --network "$net" -v "$work:/work:ro" "$image" sh -eu <<'EOF'
export DEBIAN_FRONTEND=noninteractive
use() { # <folder> <key>: a computer that has not used the repository before
  mkdir -p /etc/apt/keyrings
  cp "/work/$2" /etc/apt/keyrings/canimal.asc
  sed "s|https://docs.canimal.io/apt|http://web/$1|" /work/apt/canimal.sources > /etc/apt/sources.list.d/canimal.sources
  rm -rf /var/lib/apt/lists/*
}
refused() { # <what> <message> <command...>
  what=$1 message=$2
  shift 2
  if "$@" > /tmp/log 2>&1 || ! grep -q "$message" /tmp/log; then cat /tmp/log; echo "FAIL: $what"; exit 1; fi
  echo "refused, $what: $(grep -m 1 "$message" /tmp/log)"
}
old=$(sed -n 's/^Version: //p' /work/apt/Packages | uniq | tail -n 2 | head -n 1)
new=$(sed -n 's/^Version: //p' /work/apt/Packages | tail -n 1)
use apt apt/canimal.asc
apt-get update > /tmp/log 2>&1 || { cat /tmp/log; exit 1; }
if grep '^[WE]:' /tmp/log; then exit 1; fi
apt-get install -y "canimal=$old" > /tmp/log 2>&1 || { cat /tmp/log; exit 1; }
test "$(canimal --version)" = "canimal $old"
apt-get install -y canimal > /tmp/log 2>&1 || { cat /tmp/log; exit 1; }
test "$(canimal --version)" = "canimal $new"
command -v curl > /dev/null
echo "installed $old, upgraded to $new, $(dfu-util --version | head -n 1)"
apt-get purge -y canimal > /dev/null 2>&1
# Only this repository from here on; dfu-util and curl stay installed.
rm -f /etc/apt/sources.list /etc/apt/sources.list.d/*
use apt other-key.asc
refused 'other key' 'is not signed' apt-get update
use tampered-InRelease apt/canimal.asc
refused 'changed InRelease' 'is not signed' apt-get update
use tampered-Packages apt/canimal.asc
refused 'changed Packages' 'Hash Sum mismatch' apt-get update
use tampered-deb apt/canimal.asc
apt-get update > /dev/null 2>&1
refused 'changed package' 'Hash Sum mismatch' apt-get install -y canimal
EOF
done
echo "PASS: apt repository"

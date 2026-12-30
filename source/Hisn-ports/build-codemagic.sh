#!/usr/bin/env bash
set -euo pipefail

case "${1:-}" in
  rootful) theos_repo=theos/theos; theos_rev=304e0799973e8145f32e4ca2de6c747a84b758ce ;;
  roothide) theos_repo=roothide/theos; theos_rev=038e89b60f86d3a680417554acc19aca51b8f07d ;;
  *) printf 'Expected rootful or roothide\n' >&2; exit 2 ;;
esac

cd "$(dirname "${BASH_SOURCE[0]}")/../.."
repo=$PWD
work=$(mktemp -d "${TMPDIR:-/tmp}/hisn-build.XXXXXX")
trap 'rm -rf -- "$work"' EXIT

checkout() {
  git init --quiet "$3"
  git -C "$3" fetch --quiet --depth=1 "$1" "$2"
  git -C "$3" checkout --quiet --detach FETCH_HEAD
}

xcodebuild -version
brew install ldid dpkg xz
checkout https://github.com/Yousef-Dev921/Hisn.git 5884ad5932dc88cf0cb9e607de891781c76d4377 "$work/upstream"
checkout "https://github.com/$theos_repo.git" "$theos_rev" "$work/theos"
git -C "$work/theos" submodule update --init --recursive --depth=1

git init --quiet "$work/sdks"
git -C "$work/sdks" sparse-checkout set iPhoneOS16.5.sdk
git -C "$work/sdks" fetch --quiet --depth=1 https://github.com/theos/sdks.git 4e758fde09452752d94494591eba65624e4aa56e
git -C "$work/sdks" checkout --quiet --detach FETCH_HEAD
mkdir -p "$work/theos/sdks"
mv "$work/sdks/iPhoneOS16.5.sdk" "$work/theos/sdks/"
export THEOS="$work/theos"

python3 -I source/Hisn-ports/prepare.py "$1" "$work/upstream" "$work/port"
python3 -I source/Hisn-ports/check-source.py "$1" "$work/port"
make -C "$work/port" -j3 package FINALPACKAGE=1 PACKAGE_VERSION='1.0.2-1~ratu1'
packages=("$work/port"/packages/*.deb)
[[ "${#packages[@]}" = 1 && -f "${packages[0]}" ]]
python3 -I source/Hisn-ports/check-deb.py "$1" "${packages[0]}"
mkdir -p "$repo/out"
cp "${packages[0]}" "$repo/out/"
(cd "$repo/out" && shasum -a 256 "${packages[0]##*/}" > SHA256SUMS)

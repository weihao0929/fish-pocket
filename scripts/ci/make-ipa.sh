#!/usr/bin/env bash
# 把一个未签名的 .xcarchive 打成 TrollStore 能直接装的 IPA。
#
# 步骤：从 archive 里取 .app → 用 ldid 给每个 Mach-O 签名（主 binary 带 entitlements，
# 框架和 dylib 只签名）→ 装进 Payload/ → 打 zip。
#
# 用法：scripts/ci/make-ipa.sh <archive.xcarchive> <输出.ipa>
#
# 依赖：ldid（brew install ldid）。
set -euo pipefail

ARCHIVE="${1:?用法: make-ipa.sh <archive.xcarchive> <out.ipa>}"
OUT="${2:?用法: make-ipa.sh <archive.xcarchive> <out.ipa>}"
# 打成绝对路径：下面要 cd 进临时目录再 zip，相对路径会指错地方。
mkdir -p "$(dirname "$OUT")"
OUT="$(cd "$(dirname "$OUT")" && pwd)/$(basename "$OUT")"
ENTITLEMENTS="${ENTITLEMENTS:-$(cd "$(dirname "$0")" && pwd)/trollstore.entitlements}"

[ -d "$ARCHIVE" ] || { echo "archive 不存在: $ARCHIVE" >&2; exit 1; }
[ -f "$ENTITLEMENTS" ] || { echo "entitlements 不存在: $ENTITLEMENTS" >&2; exit 1; }
command -v ldid >/dev/null || { echo "没有 ldid：brew install ldid" >&2; exit 1; }

APP="$(find "$ARCHIVE/Products/Applications" -maxdepth 1 -name '*.app' -print -quit)"
[ -n "$APP" ] || { echo "archive 里没有 .app" >&2; exit 1; }
echo "app: $APP"

EXECUTABLE="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleExecutable' "$APP/Info.plist")"
BUNDLE_ID="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$APP/Info.plist")"
echo "bundle id: $BUNDLE_ID"
echo "executable: $EXECUTABLE"

# Xcode 的未签名 archive 里还可能留着旧的 _CodeSignature，签完再补一个假的进去没用，删掉重签。
find "$APP" -name '_CodeSignature' -type d -prune -exec rm -rf {} +
find "$APP" -name 'embedded.mobileprovision' -delete

signed=0
skipped=0

# 先给所有内嵌的 Mach-O（框架、dylib、静态库不在此列）签名，最后签主 binary：
# 主 binary 带着 entitlements，放在最后免得被覆盖。
while IFS= read -r -d '' file; do
    if [ "$file" = "$APP/$EXECUTABLE" ]; then
        continue
    fi
    if file "$file" | grep -q 'Mach-O'; then
        ldid -S "$file"
        signed=$((signed + 1))
    else
        skipped=$((skipped + 1))
    fi
done < <(find "$APP" -type f -print0)

echo "内嵌签名: $signed 个 Mach-O（跳过非 Mach-O $skipped 个）"

# app extension（.appex）要带自己的 entitlements：ldid 只签名不给 entitlements 时，
# 扩展读不到 App Group 容器，分享进来的东西交不出去。所以上面那轮签完之后再签一次。
APPEX_ENTITLEMENTS="${APPEX_ENTITLEMENTS:-$(cd "$(dirname "$0")" && pwd)/trollstore-appex.entitlements}"
if [ -d "$APP/PlugIns" ]; then
    [ -f "$APPEX_ENTITLEMENTS" ] || { echo "appex entitlements 不存在: $APPEX_ENTITLEMENTS" >&2; exit 1; }
    while IFS= read -r -d '' appex; do
        exe="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleExecutable' "$appex/Info.plist" 2>/dev/null || true)"
        [ -n "$exe" ] && [ -f "$appex/$exe" ] || continue
        ldid -S"$APPEX_ENTITLEMENTS" "$appex/$exe"
        echo "  appex 已签名: $(basename "$appex") / $exe"
        if ldid -e "$appex/$exe" | grep -q '\$('; then
            echo "ERROR: appex 签名里还有没展开的 Xcode 变量" >&2
            exit 1
        fi
    done < <(find "$APP/PlugIns" -maxdepth 1 -name '*.appex' -type d -print0)
fi

ldid -S"$ENTITLEMENTS" "$APP/$EXECUTABLE"
echo "主 binary 已签名（带 entitlements）"

# 复核：主 binary 的 entitlements 里不该再有没展开的 $( )。
if ldid -e "$APP/$EXECUTABLE" | grep -q '\$('; then
    echo "ERROR: 签名里还有没展开的 Xcode 变量" >&2
    ldid -e "$APP/$EXECUTABLE" >&2
    exit 1
fi
ldid -e "$APP/$EXECUTABLE"

STAGE="$(mktemp -d)"
mkdir -p "$STAGE/Payload"
cp -R "$APP" "$STAGE/Payload/"

# Payload 里不留 xcarchive 的调试符号和别的杂物。
find "$STAGE/Payload" -name '*.dSYM' -type d -prune -exec rm -rf {} +

rm -f "$OUT"
(cd "$STAGE" && zip -qry "$OUT" Payload)
rm -rf "$STAGE"

echo
echo "IPA: $OUT"
ls -lh "$OUT"
echo "sha256: $(shasum -a 256 "$OUT" | cut -d' ' -f1)"
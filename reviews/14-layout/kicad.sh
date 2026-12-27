#!/bin/sh
# 用隔离配置运行 kicad-cli，不碰用户自己的 KiCad 设置。用法：kicad.sh sch erc ...
R=$(cd "$(dirname "$0")/../.." && pwd)
export KICAD_CONFIG_HOME="$R/.tools/mech/config" XDG_CACHE_HOME="$R/.tools/mech/cache" FONTCONFIG_FILE="$R/.tools/mech/config/local-fonts.conf"
exec /Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli "$@"

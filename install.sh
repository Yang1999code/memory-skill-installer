#!/bin/bash
# ============================================
# /记忆 Skill 一键安装脚本
# 支持 Claude Code + OpenCode
# 使用方法：bash install.sh
# ============================================

set -e

SKILL_DIR="$HOME/.claude/skills/记忆"
OPENCODE_PLUGIN_DIR="$HOME/.config/opencode/plugins/记忆"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "================================"
echo "  /记忆 Skill 一键安装"
echo "================================"

# ---- Claude Code ----
echo ""
echo "[1/4] 安装 Claude Code Skill..."

mkdir -p "$SKILL_DIR"
cp "$SCRIPT_DIR/files/claude-code/SKILL.md" "$SKILL_DIR/SKILL.md"
cp "$SCRIPT_DIR/files/claude-code/extract.py" "$SKILL_DIR/extract.py"
echo "  ✓ SKILL.md → $SKILL_DIR/"
echo "  ✓ extract.py → $SKILL_DIR/"

# 注册触发器到 CLAUDE.md
CLAUDE_MD="$HOME/.claude/CLAUDE.md"
if ! grep -q "记忆总结" "$CLAUDE_MD" 2>/dev/null; then
    cat "$SCRIPT_DIR/files/claude-code/trigger.txt" >> "$CLAUDE_MD"
    echo "  ✓ 触发器已注册到 CLAUDE.md"
else
    echo "  ✓ 触发器已存在，跳过"
fi

# ---- OpenCode ----
echo ""
echo "[2/4] 安装 OpenCode 插件..."

mkdir -p "$OPENCODE_PLUGIN_DIR"
cp "$SCRIPT_DIR/files/opencode/plugin.js" "$OPENCODE_PLUGIN_DIR/plugin.js"
cp "$SCRIPT_DIR/files/opencode/package.json" "$OPENCODE_PLUGIN_DIR/package.json"
echo "  ✓ plugin.js → $OPENCODE_PLUGIN_DIR/"

# 注册到 opencode.json
OPENCODE_JSON="$HOME/.config/opencode/opencode.json"
if [ -f "$OPENCODE_JSON" ]; then
    if ! grep -q "记忆" "$OPENCODE_JSON" 2>/dev/null; then
        # 用 python 在 plugin 数组中追加本地路径
        python3 -c "
import json
with open('$OPENCODE_JSON', 'r', encoding='utf-8') as f:
    cfg = json.load(f)
plugins = cfg.get('plugin', [])
if './plugins/记忆' not in plugins:
    plugins.append('./plugins/记忆')
    cfg['plugin'] = plugins
    with open('$OPENCODE_JSON', 'w', encoding='utf-8') as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
print('done')
" 2>/dev/null && echo "  ✓ 已注册到 opencode.json" || echo "  ⚠ 请手动在 opencode.json 的 plugin 数组中添加 \"./plugins/记忆\""
    else
        echo "  ✓ 已在 opencode.json 中，跳过"
    fi
else
    echo "  ⚠ 未找到 opencode.json，请手动配置"
fi

# ---- 项目记忆目录 ----
echo ""
echo "[3/4] 创建示例项目记忆目录..."

# 在脚本所在目录（或用户指定目录）创建 项目记忆/
DEMO_DIR="${1:-$SCRIPT_DIR}"
mkdir -p "$DEMO_DIR/项目记忆"
echo "  ✓ $DEMO_DIR/项目记忆/ 已创建"

# ---- 完成 ----
echo ""
echo "[4/4] 验证安装..."

OK=true
[ -f "$SKILL_DIR/SKILL.md" ] && echo "  ✓ Claude Code SKILL.md" || { echo "  ✗ Claude Code SKILL.md 缺失"; OK=false; }
[ -f "$SKILL_DIR/extract.py" ] && echo "  ✓ Claude Code extract.py" || { echo "  ✗ Claude Code extract.py 缺失"; OK=false; }
[ -f "$OPENCODE_PLUGIN_DIR/plugin.js" ] && echo "  ✓ OpenCode plugin.js" || { echo "  ✗ OpenCode plugin.js 缺失"; OK=false; }

echo ""
if [ "$OK" = true ]; then
    echo "================================"
    echo "  安装成功！"
    echo ""
    echo "  用法："
    echo "    /记忆       → 生成新会话文件"
    echo "    /记忆总结   → 更新 wiki目录.md + 习惯.md"
    echo "================================"
else
    echo "⚠ 部分安装失败，请检查上方提示"
fi

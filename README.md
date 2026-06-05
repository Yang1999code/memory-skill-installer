# 记忆 Skill 一键安装包

Claude Code / OpenCode 的记忆 Skill 一键安装工具，自动配置 AI 编码助手的持久化记忆功能。

## 内容

- **install.sh** — 主安装脚本
- **使用文档.md** — 详细使用说明
- **files/claude-code/** — Claude Code 适配文件
  - `SKILL.md` — Skill 定义文件
  - `extract.py` — 记忆提取脚本
  - `trigger.txt` — 触发词配置
- **files/opencode/** — OpenCode 适配文件
  - `package.json` — 插件元数据
  - `plugin.js` — 插件主逻辑

## 安装

```bash
chmod +x install.sh
./install.sh
```

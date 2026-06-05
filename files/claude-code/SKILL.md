---
name: 记忆
description: 每次输入 /记忆 生成新编号会话文件（从 JSONL 原文提取）。输入 /记忆总结 更新 wiki目录.md 和 习惯.md。Trigger: /记忆
trigger: /记忆
allowed-tools: [Read, Write, Glob, Grep, Bash]
---

# /记忆

两个命令：`/记忆` 和 `/记忆总结`

---

## `/记忆`

**从 JSONL 原文直接提取，保证完整不概括。**

1. 并行执行：
   - `mkdir -p "项目记忆"`
   - `ls "项目记忆"/会话-*.md 2>/dev/null | sed 's/.*会话-//' | sed 's/\.md//' | sort -n | tail -1` → 最大编号 N，下一个为 N+1（无文件则从 001）

2. 运行 extract.py 从 JSONL 提取会话内容：
   ```bash
   python3 ~/.claude/skills/记忆/extract.py "$(pwd)"
   ```

   脚本会：
   - 自动找到当前项目的 JSONL 文件（`~/.claude/projects/<slug>/*.jsonl`）
   - 提取 `/记忆` 之前的所有对话轮次
   - **逐字提取** Thinking 块、Agent 回答、工具调用参数（从 JSONL 原文，不概括不省略）
   - 输出 markdown 格式

3. 将 extract.py 输出中 `---MARKDOWN---` 之后的内容写入 `项目记忆/会话-XXX.md`（替换标题中的 `#XXX` 为实际编号）

4. 只回复：`准备好记忆`

---

## `/记忆总结`

读取所有 `项目记忆/会话-*.md`，不删除任何内容，只更新两个文件：

### 更新 `项目记忆/wiki目录.md`

```markdown
# Wiki 目录

> 最后更新：YYYY-MM-DD HH:MM
> 共 N 个会话

## 主题分组

### 主题A：xxx
- 会话#001 交流#1-3 — 简述内容
- 会话#003 交流#2-5 — 简述内容

### 主题B：xxx
- 会话#002 交流#1-4 — 简述内容

## 会话索引

| 编号 | 来源 | 时间 | 交流数 | 主题标签 |
|------|------|------|--------|----------|
| #001 | Claude Code | MM-DD | 5 | 主题A |
| #002 | OpenCode | MM-DD | 3 | 主题B |
| #003 | Claude Code | MM-DD | 8 | 主题A, 主题B |
```

主题识别：按内容相似度分组，把涉及同一话题的编号和交流块归到一起。

### 更新 `项目记忆/习惯.md`

```markdown
# 用户习惯

> 最后更新：YYYY-MM-DD HH:MM

## 沟通风格
- <观察>

## 技术偏好
- <观察>

## 常见话题
- <观察>

## 更新日志
| 日期 | 新增观察 |
|------|----------|
| YYYY-MM-DD | <观察> |
```

只追加新观察，不删已有内容。

### 完成后只回复

```
总结已更新
```

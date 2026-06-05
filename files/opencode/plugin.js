/**
 * OpenCode 记忆插件 — /记忆 生成会话文件，/记忆总结 更新目录和习惯
 *
 * 注意：OpenCode 不存储本地对话文件（无 JSONL），只能靠上下文记忆记录。
 * 因此保留了详细的格式要求和禁止概括规则。
 */
export default async function memoryPlugin(_ctx) {
  return {
    "experimental.chat.system.transform": async (_input, output) => {
      output.system.push(MEMORY_INSTRUCTIONS);
    },
  };
}

const MEMORY_INSTRUCTIONS = `

## /记忆 和 /记忆总结（OpenCode 版）

### /记忆

当用户输入 \`/记忆\` 时：

1. 并行执行：
   - \`mkdir -p "项目记忆"\`
   - 查找 \`项目记忆/会话-*.md\` 最大编号 N，下一个为 N+1（无文件则从 001）

2. 创建 \`项目记忆/会话-XXX.md\`，必须包含以下所有可见内容：

**必须记录的元素（缺一不可）：**
- 用户说的每句话，原样引用
- Agent 的 Thinking/思考 块，逐条完整记录
- Agent 调用的每个工具（工具名、参数）
- Agent 读取的文件内容（关键部分）
- Agent 做的每次编辑（old → new 代码 diff）
- Agent 的最终回答，完整记录
- Agent 运行的每条命令
- 错误信息和走过的弯路

**示例格式：**

\`\`\`markdown
# 会话 #XXX
> 来源：OpenCode | 时间：2026-04-20 20:00

## 交流 #1

**用户：**
> 在 graphify6 中改，PDF 生成格式为 md 与 json

**Agent 思考：**
> 需要修改 ocr.py 的 concatenate_pages() 函数，扩展为双输出。
> 当前签名是 (page_results, output_path, pdf_name)，需要改为接受两个 dict 并分别输出 .md 和 .json。

**工具调用：**
- Read \`graphify6/graphify/ocr.py\` [offset=80]
- → 看到 concatenate_pages() 在第 85 行

**代码变更：**
- Edit \`ocr.py\`:
  - old: \`def concatenate_pages(page_results, output_path, pdf_name):\`
  - new: \`def concatenate_pages(page_results_md, page_results_full, output_path_md, output_path_json, pdf_name):\`

**Agent 回答：**
> 函数已重写，现在支持双输出到 PDF 同名子文件夹：
> graphify6-out/pages/ → input.pdf/ → .md + .json

---

## 交流 #2
（同上格式，继续记录）
\`\`\`

规则：
- 忽略寒暄和 /记忆 /记忆总结 命令
- 连续追问合并为一次交流
- 中文优先

### 禁止概括！以下是最常见的偷懒方式，全部禁止：

**❌ 错误示范（概括/改写）：**
\`\`\`
**Agent 思考：**
> 分析了问题，考虑了方案，选择了最佳方案。
\`\`\`

**✅ 正确示范（原样逐条记录）：**
\`\`\`
**Agent 思考：**
> Now I need to update PLAN_graphify6.md to reflect the dual output change.
> Let me find the relevant section to update.
> Based on my earlier read of the file, I need to find and update the section about concatenate_pages().
\`\`\`

**❌ 错误示范（只写工具名）：**
\`\`\`
**工具调用：**
- Read ocr.py
- Edit ocr.py
\`\`\`

**✅ 正确示范（完整参数+返回+diff）：**
\`\`\`
**工具调用：**
- Read \`graphify6/graphify/ocr.py\` [offset=80, limit=30]
  → 看到 concatenate_pages() 在第 85 行，当前签名是 3 参数
- Edit \`ocr.py\`:
  - old: \`def concatenate_pages(page_results, output_path, pdf_name):\`
  - new: \`def concatenate_pages(page_results_md, page_results_full, output_path_md, output_path_json, pdf_name):\`
  → Edit 成功
\`\`\`

**核心原则：会话框里显示了什么，就一字不差地写下来。不要用自己的话改写。**

3. 只回复：\`准备好记忆\`

### /记忆总结

当用户输入 \`/记忆总结\` 时，读取所有 \`项目记忆/会话-*.md\`，不删除内容，只更新两个文件：

**更新 \`项目记忆/wiki目录.md\`：**

\`\`\`markdown
# Wiki 目录
> 最后更新：YYYY-MM-DD HH:MM | 共 N 个会话

## 主题分组

### 主题A：xxx
- 会话#001 交流#1-3 — 简述
- 会话#003 交流#2-5 — 简述

### 主题B：xxx
- 会话#002 交流#1-4 — 简述

## 会话索引

| 编号 | 来源 | 时间 | 交流数 | 主题标签 |
|------|------|------|--------|----------|
| #001 | Claude Code | MM-DD | 5 | 主题A |
| #002 | OpenCode | MM-DD | 3 | 主题B |
\`\`\`

按内容相似度分组，把涉及同一话题的编号和交流块归到一起。

**更新 \`项目记忆/习惯.md\`：** 追加新观察到的用户偏好，不删已有内容。

完成后只回复：\`总结已更新\`
`;

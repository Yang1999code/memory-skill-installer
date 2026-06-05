"""Extract conversation turns from Claude Code JSONL for /记忆 skill.

Usage: python3 extract.py [CWD]

Reads the current project's JSONL, extracts all turns before /记忆 was invoked,
and outputs markdown with verbatim Thinking, Agent text, and Tool calls.
"""
import json, sys, io, os, glob, re
from datetime import datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def get_project_slug(cwd):
    """Derive project slug from CWD (matches Claude Code's algorithm)."""
    return re.sub(r'[^a-zA-Z0-9]', '-', cwd).strip('-')

def find_jsonl_path(cwd):
    """Find the most recently modified JSONL for the current project."""
    home = os.path.expanduser("~")
    slug = get_project_slug(cwd)
    jsonl_dir = os.path.join(home, ".claude", "projects", slug)
    if not os.path.isdir(jsonl_dir):
        return None
    jsonl_files = [f for f in glob.glob(os.path.join(jsonl_dir, "*.jsonl"))
                   if 'subagent' not in f]
    if not jsonl_files:
        return None
    return max(jsonl_files, key=os.path.getmtime)

def should_skip(text):
    """Skip IDE notifications, system reminders, and plan mode notices."""
    skip_contains = [
        '<ide_opened_file>', '<ide_selection>',
        'Called the Read tool', '<system-reminder>',
        'Plan mode is active', 'A plan file exists',
        'Exited Plan Mode', 'User has approved your plan',
    ]
    skip_starts = [
        '[Request interrupted by user',
    ]
    if any(p in text for p in skip_contains):
        return True
    if any(text.startswith(p) for p in skip_starts):
        return True
    return False

def is_memory_trigger(text):
    """Detect /记忆 skill content injection — the main trigger marker.

    Only match the SKILL.md content injection (Base directory for this skill:...记忆)
    to avoid double-counting: each /记忆 produces both a command-message AND
    a skill content injection. We only want to track the skill content one.
    """
    if text.startswith('Base directory for this skill:') and '\u8bb0\u5fc6' in text:
        return True
    return False

def format_tool(name, inp):
    """Format a tool call for markdown display."""
    if name == 'Read':
        path = inp.get('file_path', '')
        offset = inp.get('offset', '')
        limit = inp.get('limit', '')
        s = f"Read `{path}`"
        if offset or limit:
            s += f" [offset={offset}"
            if limit:
                s += f", limit={limit}"
            s += "]"
        return s
    elif name == 'Edit':
        path = inp.get('file_path', '')
        old = inp.get('old_string', '').replace('\n', '\\n')
        new = inp.get('new_string', '').replace('\n', '\\n')
        s = f"Edit `{path}`:\n"
        s += f"  - old: `{old[:150]}{'...' if len(old) > 150 else ''}`\n"
        s += f"  - new: `{new[:150]}{'...' if len(new) > 150 else ''}`"
        return s
    elif name == 'Write':
        path = inp.get('file_path', '')
        clen = len(inp.get('content', ''))
        return f"Write `{path}` ({clen} chars)"
    elif name == 'Bash':
        cmd = inp.get('command', '')[:150]
        return f"Bash `{cmd}`"
    elif name == 'Grep':
        pat = inp.get('pattern', '')
        path = inp.get('path', '')
        return f"Grep `{pat}` in `{path}`"
    elif name == 'Glob':
        pat = inp.get('pattern', '')
        return f"Glob `{pat}`"
    elif name == 'Agent':
        desc = inp.get('description', '')
        stype = inp.get('subagent_type', '')
        return f"Agent ({stype}: {desc})"
    elif name == 'AskUserQuestion':
        q = inp.get('questions', [{}])[0].get('question', '')[:100]
        return f"AskUserQuestion: {q}"
    elif name == 'Skill':
        sk = inp.get('skill', '')
        return f"Skill `{sk}`"
    else:
        return f"{name}({json.dumps(inp, ensure_ascii=False)[:120]})"

def find_memory_trigger_lines(parsed_lines):
    """Find line indices where /记忆 was triggered."""
    trigger_lines = []
    for i, obj in enumerate(parsed_lines):
        if obj.get('type') == 'user':
            content = obj.get('message', {}).get('content', [])
            if isinstance(content, str):
                content = [{'type': 'text', 'text': content}]
            for c in content:
                if isinstance(c, dict) and c.get('type') == 'text':
                    if is_memory_trigger(c.get('text', '')):
                        trigger_lines.append(i)
    return trigger_lines

def parse_jsonl(jsonl_path):
    """Parse JSONL file into a list of parsed objects."""
    parsed = []
    for line in open(jsonl_path, encoding='utf-8'):
        try:
            parsed.append(json.loads(line))
        except:
            parsed.append(None)
    return parsed

def extract_turns(jsonl_path):
    """Parse JSONL and extract turns between the last two /记忆 triggers.

    If there's only one /记忆 trigger: extract from start to that trigger.
    If there are N triggers: extract from trigger[N-1] to trigger[N].
    """
    parsed = parse_jsonl(jsonl_path)
    trigger_lines = find_memory_trigger_lines(parsed)

    if not trigger_lines:
        # No /记忆 found — extract everything
        start_line = 0
        end_line = len(lines)
    elif len(trigger_lines) == 1:
        # First /记忆 — extract from start to first trigger
        start_line = 0
        end_line = trigger_lines[0]
    else:
        # Multiple /记忆 — extract from second-to-last to last trigger
        start_line = trigger_lines[-2]
        end_line = trigger_lines[-1]

    turns = []
    current_turn = None

    for i in range(start_line, end_line):
        obj = parsed[i]
        if obj is None:
            continue

        t = obj.get('type', '')

        if t == 'user':
            msg = obj.get('message', {})
            content = msg.get('content', [])
            if isinstance(content, str):
                content = [{'type': 'text', 'text': content}]

            for c in content:
                if not isinstance(c, dict) or c.get('type') != 'text':
                    continue
                text = c.get('text', '')

                if should_skip(text):
                    continue

                # Skip skill loads (noise)
                if text.startswith('Base directory for this skill:'):
                    continue

                current_turn = {
                    'user': text,
                    'thinking': [],
                    'agent_text': [],
                    'tools': [],
                }
                turns.append(current_turn)

        elif t == 'assistant' and current_turn is not None:
            msg = obj.get('message', {})
            content = msg.get('content', [])
            if isinstance(content, str):
                continue
            for c in content:
                if not isinstance(c, dict):
                    continue
                ct = c.get('type', '')
                if ct == 'thinking':
                    current_turn['thinking'].append(c.get('thinking', ''))
                elif ct == 'text':
                    txt = c.get('text', '')
                    if txt.strip():
                        current_turn['agent_text'].append(txt)
                elif ct == 'tool_use':
                    current_turn['tools'].append({
                        'name': c.get('name', ''),
                        'input': c.get('input', {}),
                    })

    return turns

def format_markdown(turns):
    """Format extracted turns as session markdown."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = ["# 会话 #XXX", f"> 来源：Claude Code | 时间：{now}", ""]

    for i, turn in enumerate(turns):
        lines.append(f"## 交流 #{i+1}")
        lines.append("")

        # User message (verbatim)
        lines.append("**用户：**")
        for para in turn['user'].split('\n'):
            if para.strip():
                lines.append(f"> {para}")
        lines.append("")

        # Thinking (verbatim from JSONL)
        if turn['thinking']:
            lines.append("**Agent 思考：**")
            for thk in turn['thinking']:
                for para in thk.split('\n'):
                    if para.strip():
                        lines.append(f"> {para}")
            lines.append("")

        # Agent text (verbatim from JSONL)
        if turn['agent_text']:
            lines.append("**Agent 回答：**")
            for txt in turn['agent_text']:
                for para in txt.split('\n'):
                    if para.strip():
                        lines.append(f"> {para}")
            lines.append("")

        # Tool calls (with parameters)
        if turn['tools']:
            lines.append("**工具调用：**")
            for tool in turn['tools']:
                lines.append(f"- {format_tool(tool['name'], tool['input'])}")
            lines.append("")

        lines.append("---")
        lines.append("")

    return '\n'.join(lines)

if __name__ == '__main__':
    cwd = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    jsonl_path = find_jsonl_path(cwd)

    if not jsonl_path:
        print(f"ERROR: No JSONL found for project {cwd}")
        sys.exit(1)

    turns = extract_turns(jsonl_path)
    md = format_markdown(turns)

    # Stats for debugging
    total_think = sum(sum(len(t) for t in turn['thinking']) for turn in turns)
    total_agent = sum(sum(len(t) for t in turn['agent_text']) for turn in turns)
    total_tools = sum(len(turn['tools']) for turn in turns)

    print(f"EXTRACTED: {len(turns)} turns | {total_think} chars thinking | {total_agent} chars agent | {total_tools} tools")
    print(f"---MARKDOWN---")
    print(md)

#!/usr/bin/env python3
"""
PreToolUse hook — blocks shell commands that change files, so that all file
changes go through the Write/Edit tools (and the hooks that guard them).

This is a best-effort check of the command text, not a sandbox: a script or
npm task that writes files internally is not detected.

Exit codes:
  0 → allowed
  2 → blocked (stderr message fed back to Claude)
"""

import json
import os
import re
import shlex
import sys

WRITERS = {
    "tee", "cp", "mv", "rm", "rmdir", "mkdir", "touch", "truncate", "dd", "ln",
    "install", "rsync", "chmod", "chown", "patch", "unzip", "tar", "curl_o",
    "wget", "ed", "ex", "vi", "vim", "nano", "shred", "unlink", "eval",
}
INTERPRETERS = re.compile(r"^(python[\d.]*|node|ruby|perl|php|bash|sh|zsh|osascript)$")
# command name -> pattern of arguments that make it write
WRITE_FLAGS = {
    "sed": r"^(-[a-zA-Z]*i.*|--in-place.*)$",
    "perl": r"^-[a-zA-Z]*i.*$",
    "awk": r"^(inplace|.*>.*)$",
    "sort": r"^(-o.*|--output.*)$",
    "find": r"^-(delete|fprint.*|fls)$",
    "curl": r"^(-[a-zA-Z]*[oO].*|--output.*|--remote-name.*)$",
    "eslint": r"^--fix$",
    "prettier": r"^(-w|--write)$",
    "npm": r"^(i|install|uninstall|update|ci|init|--fix)$",
    "npx": r"^(--fix|--write)$",
    "git": r"^(apply|am|restore|reset|checkout|clean|rm|mv|stash|merge|rebase|pull|revert|cherry-pick|--output.*)$",
}
PREFIXES = {"sudo", "env", "xargs", "nohup", "time", "command", "nice", "exec",
            "then", "do", "else", "elif", "if", "while", "until", "!", "{"}
HEREDOC = re.compile(r"(?<!<)<<-?\s*(['\"]?)(\w+)\1([^\n]*)\n.*?^\s*\2\s*$", re.S | re.M)


def split_commands(command):
    """Return a list of simple commands, each a list of tokens."""
    command = HEREDOC.sub(r"<< \2 \3", command).replace("\\\n", " ")
    lexer = shlex.shlex(command.replace("\n", " \n "), posix=True, punctuation_chars=True)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    commands, current = [], []
    for token in lexer:
        if token and set(token) <= set(";|&()\n"):
            commands.append(current)
            current = []
        else:
            current.append(token)
    commands.append(current)
    return [c for c in commands if c]


def check_redirects(tokens):
    for i, token in enumerate(tokens):
        if ">" in token and set(token) <= set("<>&|"):
            target = tokens[i + 1] if i + 1 < len(tokens) else ""
            is_fd = token.endswith("&") and (target.isdigit() or target == "-")
            if not is_fd and target != "/dev/null":
                return f"output redirection to '{target}'"
    return None


def check_command(tokens):
    reason = check_redirects(tokens)
    if reason:
        return reason
    words = list(tokens)
    while words and (words[0] in PREFIXES or re.match(r"^\w+=", words[0])
                     or words[0].startswith("-")):
        words.pop(0)
    if not words:
        return None
    name, args = os.path.basename(words[0]), words[1:]
    if name in WRITERS:
        return f"'{name}' changes files"
    pattern = WRITE_FLAGS.get(name)
    if pattern:
        for arg in args:
            if re.match(pattern, arg):
                return f"'{name} {arg}' changes files"
    if name == "find":
        for i, arg in enumerate(args):
            if arg in ("-exec", "-execdir", "-ok"):
                return check_command(args[i + 1:])
    if INTERPRETERS.match(name) and args not in (["--version"], ["-v"], ["-V"]):
        if any(re.match(r"^(-[a-zA-Z]*[ce]|--eval.*)$", a) for a in args):
            return f"inline code passed to '{name}'"
        redirect = next((i for i, a in enumerate(args) if a.startswith("<")), len(args))
        if all(a.startswith("-") for a in args[:redirect]):
            return f"code piped into '{name}'"
    return None


def find_violation(command):
    # Command substitutions run even inside double quotes.
    for inner in re.findall(r"\$\(([^()]*)\)|`([^`]*)`", HEREDOC.sub("", command)):
        text = "".join(inner)
        if text != command:
            reason = find_violation(text)
            if reason:
                return reason
    for tokens in split_commands(command):
        reason = check_command(tokens)
        if reason:
            return reason
    return None


def main():
    try:
        data = json.load(sys.stdin)
        command = data.get("tool_input", {}).get("command", "")
        reason = find_violation(command)
    except Exception as error:  # fail closed: unparseable commands are blocked
        reason = f"the command could not be checked ({error})"
    if reason:
        print(
            f"Blocked: {reason}.\n"
            "Change files only with the Write or Edit tools. "
            "If those cannot do it, ask the user to run the command.",
            file=sys.stderr,
        )
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()

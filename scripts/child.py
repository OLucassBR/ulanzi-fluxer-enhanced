"""Subprocess diagnostics for disposable test installations only."""
from pathlib import Path
import re
import subprocess


def clean(raw,home):
    text=raw.decode("utf-8","replace")
    paths=(str(home),str(Path.home()),str(Path(__file__).resolve().parents[1]))
    for value in sorted(paths,key=len,reverse=True):
        if len(value)>1:
            text=text.replace(value,"<dir>")
    text=re.sub(r"(?i)(?:authorization|password|token|secret|cookie|api[_-]?key)\s*[:=].*","[redacted]",text)
    text=re.sub(r"(?i)(?:gh[pousr]_\w+|github_pat_\w+|[\w.%+-]+@[\w.-]+|https?://\S+|/(?:home|Users)/[^/\s]+)","[redacted]",text)
    return text.replace("\r","").replace("::",": :")[-4096:]


def run_child(args,home,env,success=True):
    # Do not forward the runner's credentials, display or session bus.
    safe={k:env[k] for k in ("HOME","XDG_DATA_HOME","XDG_CONFIG_HOME") if k in env}
    safe.update(PATH="/usr/bin:/bin",LANG="C.UTF-8")
    try:
        result=subprocess.run(args,cwd=home,env=safe,capture_output=True,timeout=30)
    except (OSError,subprocess.TimeoutExpired) as error:
        raise AssertionError(f"{Path(args[0]).name}: {type(error).__name__} "
                             f"(errno={getattr(error,'errno',None)})\n"
                             f"stdout: {clean(getattr(error,'stdout',None) or b'',home)}\n"
                             f"stderr: {clean(getattr(error,'stderr',None) or b'',home)}") from None
    if result.returncode != (0 if success else 1):
        raise AssertionError(f"{Path(args[0]).name} (subprocess) exit {result.returncode}\n"
                             f"stdout: {clean(result.stdout,home)}\nstderr: {clean(result.stderr,home)}")
    return result

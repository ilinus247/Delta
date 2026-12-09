"""Store the optional local credential outside experiment archives and the checkout."""
import getpass
import os
from pathlib import Path
import stat
import sys
import tempfile


def key_path():
    if sys.platform=="darwin":
        return Path.home()/"Library"/"Application Support"/"Project Delta Credentials"/"openai.key"
    return Path(os.environ.get("XDG_CONFIG_HOME",Path.home()/".config"))/"project-delta"/"openai.key"


def api_key():
    value = os.environ.get("OPENAI_API_KEY","").strip()
    if value:
        return value
    try:
        with os.fdopen(os.open(key_path(),os.O_RDONLY|os.O_NOFOLLOW),encoding="utf-8") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode&0o077:
                raise RuntimeError("Project Delta credential must be a private file owned by the current user")
            return stream.read(4096).strip()
    except FileNotFoundError:
        return ""


def main():
    if not sys.stdin.isatty():
        raise SystemExit("Run credential configuration in an interactive local terminal")
    value = getpass.getpass("OpenAI API key (input hidden): ").strip()
    if not value or any(c.isspace() for c in value) or len(value)>4096:
        raise SystemExit("No valid key entered")
    path = key_path()
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w",dir=path.parent,delete=False) as file:
        file.write(value+"\n")
        temporary = file.name
    os.replace(temporary,path)
    print("OpenAI credential configured for Project Delta.")


if __name__=="__main__":
    main()

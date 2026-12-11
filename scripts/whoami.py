"""Who am I: Colab account, compute units and sessions in one view.

Must run with the Python bundled with colab-cli. Rendered with gum; --json prints JSON.
"""

import argparse
import json
import re
import subprocess

USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"


def colab(*args):
    """Run a colab subcommand and return stdout only (update notices go to stderr)."""
    out = subprocess.run(["colab", *args], capture_output=True, text=True, check=True)
    return out.stdout.strip()


def account():
    """Look up userinfo with colab-cli's own credentials (system keyring); never reads or prints the token."""
    from colab_cli.auth import get_credentials

    resp = get_credentials().get(USERINFO_URL, timeout=10)
    resp.raise_for_status()
    info = resp.json()
    return {"name": info.get("name"), "email": info.get("email")}


def credits():
    text = colab("usage")
    num = lambda pat: float(re.search(pat, text).group(1))  # noqa: E731
    return {
        "balance": num(r"balance:\s*([\d.]+)"),
        "rate_per_hour": num(r"rate:\s*([\d.]+)"),
        "active_assignments": int(num(r"assignments:\s*(\d+)")),
    }


def sessions():
    """Each line looks like `[name] detail`; `[?]` means the server has it but there is no local record."""
    result = []
    for line in colab("sessions").splitlines():
        m = re.match(r"^\[(.+?)\]\s*(.*)$", line.strip())
        if m and "No active sessions" not in line:
            result.append({"name": m.group(1), "detail": m.group(2)})
    return result


def collect():
    data = {}
    for key, fn in (("account", account), ("credits", credits), ("sessions", sessions)):
        try:
            data[key] = fn()
        except Exception as e:  # one failing section must not hide the others
            data[key] = None
            data.setdefault("errors", {})[key] = f"{type(e).__name__}: {e}"
    return data


def gum_card(data):
    acc, cr, ss = data["account"], data["credits"], data["sessions"]
    w = 10
    rows = [f"{'Account':<{w}}{acc['name']} <{acc['email']}>" if acc else f"{'Account':<{w}}unavailable"]
    if cr:
        rows.append(f"{'Balance':<{w}}{cr['balance']:.2f} compute units")
        rows.append(f"{'Rate':<{w}}{cr['rate_per_hour']:.2f}/hr, {cr['active_assignments']} active")
    else:
        rows.append(f"{'Balance':<{w}}unavailable")
    if ss is None:
        rows.append(f"{'Sessions':<{w}}unavailable")
    elif not ss:
        rows.append(f"{'Sessions':<{w}}none")
    else:
        rows.extend(f"{'Sessions' if i == 0 else '':<{w}}{s['name']}  {s['detail']}" for i, s in enumerate(ss))
    subprocess.run(
        ["gum", "style", "--border", "rounded", "--padding", "0 2", "--border-foreground", "212", "\n".join(rows)],
        check=True,
    )
    for key, msg in data.get("errors", {}).items():
        subprocess.run(["gum", "style", "--foreground", "196", f"! {key}: {msg}"], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print JSON instead of the gum card")
    args = parser.parse_args()
    data = collect()
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        gum_card(data)
    raise SystemExit(1 if data.get("errors") else 0)


if __name__ == "__main__":
    main()

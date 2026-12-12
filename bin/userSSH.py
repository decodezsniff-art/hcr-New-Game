#!/usr/bin/env python3
"""userSSH: gestor local y auditable de cuentas SSH.

No usa shell=True y solo modifica cuentas cuando el operador confirma la acción.
Ejecutar como root para las operaciones de cuentas; --dry-run permite inspección.
"""
from __future__ import annotations

import argparse
import datetime as dt
import getpass
import json
import os
import pwd
import re
import secrets
import shutil
import signal
import subprocess
import sys
import tarfile
from pathlib import Path
from typing import Iterable

APP = "userSSH"
ROOT = Path(os.environ.get("USERSSH_ROOT", "/etc/userSSH"))
STATE = ROOT / "users.json"
LOG = Path(os.environ.get("USERSSH_LOG", "/var/log/userSSH.log"))
BACKUPS = ROOT / "backups"
USERNAME_RE = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")
SAFE_HOME = {"/bin/false", "/usr/sbin/nologin"}
SYSTEM_UID_MAX = 999


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def log(message: str) -> None:
    line = f"{now()} user={getpass.getuser()} {message}\n"
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as fh:
            fh.write(line)
        os.chmod(LOG, 0o600)
    except OSError:
        print(f"Aviso: no se pudo escribir {LOG}", file=sys.stderr)


def require_root(*, dry_run: bool = False) -> None:
    if not dry_run and os.geteuid() != 0:
        raise PermissionError("esta operación requiere root")


def run(cmd: list[str], *, dry_run: bool = False, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
    print("$", " ".join(cmd))
    if dry_run:
        return subprocess.CompletedProcess(cmd, 0, "", "")
    return subprocess.run(cmd, input=input_text, text=True, capture_output=True, check=False)


def validate_username(name: str) -> str:
    name = name.strip()
    if not USERNAME_RE.fullmatch(name):
        raise ValueError("nombre inválido: usa 1-32 caracteres [a-z0-9_-], comenzando por letra o _")
    if name in {"root", "daemon", "bin", "sys", "sync", "games", "man", "lp", "mail", "news", "uucp", "proxy", "www-data", "backup", "list", "irc", "gnats", "nobody", "systemd-network", "systemd-resolve", "messagebus", "sshd"}:
        raise ValueError("no se permite administrar una cuenta reservada")
    return name


def load_state() -> dict:
    if not STATE.exists():
        return {"version": 1, "users": {}}
    try:
        data = json.loads(STATE.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("users", {}), dict):
            raise ValueError
        return data
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"estado inválido en {STATE}: {exc}") from exc


def save_state(data: dict, *, dry_run: bool = False) -> None:
    if dry_run:
        return
    ROOT.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.chmod(tmp, 0o600)
    os.replace(tmp, STATE)
    os.chmod(STATE, 0o600)


def confirm(prompt: str) -> bool:
    return input(f"{prompt} [s/N]: ").strip().lower() in {"s", "si", "sí", "y", "yes"}


def parse_expiry(days: int) -> str:
    if not 1 <= days <= 3650:
        raise ValueError("los días deben estar entre 1 y 3650")
    return (dt.date.today() + dt.timedelta(days=days)).isoformat()


def user_record(name: str) -> pwd.struct_passwd:
    try:
        return pwd.getpwnam(name)
    except KeyError as exc:
        raise ValueError(f"el usuario no existe: {name}") from exc


def create_user(state: dict, *, dry_run: bool = False) -> None:
    require_root(dry_run=dry_run)
    name = validate_username(input("Nombre: "))
    if name in state["users"] or any(u.pw_name == name for u in pwd.getpwall()):
        raise ValueError("el usuario ya existe")
    raw_days = input("Días de validez [30]: ").strip() or "30"
    days = int(raw_days)
    expiry = parse_expiry(days)
    password = getpass.getpass("Contraseña: ")
    verify = getpass.getpass("Repite la contraseña: ")
    if not password or password != verify or "\n" in password or "\x00" in password:
        raise ValueError("contraseñas vacías, distintas o con caracteres no permitidos")
    if not dry_run and not confirm(f"Crear {name} hasta {expiry}?"):
        print("Cancelado")
        return
    result = run(["useradd", "--no-create-home", "--shell", "/usr/sbin/nologin", "--expiredate", expiry, name], dry_run=dry_run)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "useradd falló")
    result = run(["chpasswd"], dry_run=dry_run, input_text=f"{name}:{password}\n")
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "chpasswd falló")
    state["users"][name] = {"created": now(), "expires": expiry, "kind": "ssh"}
    save_state(state, dry_run=dry_run)
    log(f"create name={name} expires={expiry}")
    print(f"Usuario creado: {name} (expira {expiry})")


def list_users(state: dict) -> None:
    managed = state.get("users", {})
    if not managed:
        print("No hay usuarios administrados.")
        return
    print(f"{'USUARIO':<20} {'UID':>6} {'SHELL':<20} {'EXPIRACIÓN':<12} {'ESTADO'}")
    for name, meta in sorted(managed.items()):
        try:
            u = user_record(name)
            status = subprocess.run(["passwd", "-S", name], capture_output=True, text=True, check=False).stdout.split()
            state_flag = status[1] if len(status) > 1 else "?"
            print(f"{name:<20} {u.pw_uid:>6} {u.pw_shell:<20} {meta.get('expires','?'):<12} {state_flag}")
        except ValueError:
            print(f"{name:<20} {'-':>6} {'(no existe)':<20} {meta.get('expires','?'):<12} BORRADO")


def info_user(state: dict) -> None:
    name = validate_username(input("Nombre: "))
    u = user_record(name)
    print(json.dumps({"name": u.pw_name, "uid": u.pw_uid, "gid": u.pw_gid, "home": u.pw_dir, "shell": u.pw_shell, "managed": state["users"].get(name)}, indent=2, ensure_ascii=False))
    result = run(["chage", "-l", name])
    print(result.stdout or result.stderr)


def set_password(state: dict, *, dry_run: bool = False) -> None:
    require_root(dry_run=dry_run)
    name = validate_username(input("Nombre: "))
    if name not in state["users"]:
        raise ValueError("solo se pueden modificar usuarios administrados")
    password = getpass.getpass("Nueva contraseña: ")
    verify = getpass.getpass("Repite la contraseña: ")
    if not password or password != verify or "\n" in password or "\x00" in password:
        raise ValueError("contraseñas inválidas")
    if not dry_run and not confirm(f"Cambiar contraseña de {name}?"):
        return
    result = run(["chpasswd"], dry_run=dry_run, input_text=f"{name}:{password}\n")
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "chpasswd falló")
    log(f"password-change name={name}")
    print("Contraseña actualizada.")


def change_expiry(state: dict, *, dry_run: bool = False) -> None:
    require_root(dry_run=dry_run)
    name = validate_username(input("Nombre: "))
    if name not in state["users"]:
        raise ValueError("solo se pueden modificar usuarios administrados")
    expiry = parse_expiry(int(input("Días de validez: ").strip()))
    if not dry_run and not confirm(f"Cambiar expiración de {name} a {expiry}?"):
        return
    result = run(["chage", "-E", expiry, name], dry_run=dry_run)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "chage falló")
    state["users"][name]["expires"] = expiry
    save_state(state, dry_run=dry_run)
    log(f"expiry-change name={name} expires={expiry}")
    print(f"Expiración actualizada: {expiry}")


def set_lock(state: dict, *, locked: bool, dry_run: bool = False) -> None:
    require_root(dry_run=dry_run)
    name = validate_username(input("Nombre: "))
    if name not in state["users"]:
        raise ValueError("solo se pueden modificar usuarios administrados")
    action = "bloquear" if locked else "desbloquear"
    if not dry_run and not confirm(f"¿Quieres {action} {name}?"):
        return
    result = run(["usermod", "-L" if locked else "-U", name], dry_run=dry_run)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "usermod falló")
    log(f"{action} name={name}")
    print(f"Usuario {action}do.")


def delete_user(state: dict, *, dry_run: bool = False) -> None:
    require_root(dry_run=dry_run)
    name = validate_username(input("Nombre: "))
    if name not in state["users"]:
        raise ValueError("solo se pueden eliminar usuarios administrados")
    if not dry_run and not confirm(f"¿ELIMINAR {name} y sus procesos? Esta acción no se puede deshacer"):
        return
    run(["pkill", "-TERM", "-u", name], dry_run=dry_run)
    result = run(["userdel", "--force", name], dry_run=dry_run)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "userdel falló")
    state["users"].pop(name, None)
    save_state(state, dry_run=dry_run)
    log(f"delete name={name}")
    print(f"Usuario eliminado: {name}")


def connected_users() -> None:
    print("--- sesiones reportadas por who ---")
    result = run(["who"])
    print(result.stdout or "(ninguna)")
    print("--- procesos sshd/dropbear ---")
    rows: list[str] = []
    result = run(["ps", "-eo", "user=,pid=,ppid=,comm=", "--no-headers"])
    if result.returncode == 0:
        rows.extend(
            line for line in result.stdout.splitlines()
            if any(process in line.lower().split()[-1:] for process in ("sshd", "dropbear"))
        )
    print("\n".join(rows) if rows else "(ningún proceso detectado)")
    print("--- sockets SSH establecidos ---")
    result = run(["ss", "-Hntp", "state", "established"])
    print(result.stdout or "(ninguno o ss no disponible)")


def backup_accounts(*, dry_run: bool = False) -> None:
    require_root(dry_run=dry_run)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    target = BACKUPS / f"accounts-{stamp}.tar.gz"
    if dry_run:
        print(f"Se crearía: {target}")
        return
    BACKUPS.mkdir(parents=True, exist_ok=True)
    os.chmod(BACKUPS, 0o700)
    with tarfile.open(target, "w:gz") as archive:
        for path in (Path("/etc/passwd"), Path("/etc/group"), Path("/etc/shadow"), Path("/etc/gshadow"), STATE):
            if path.exists():
                archive.add(path, arcname=str(path).lstrip("/"))
    os.chmod(target, 0o600)
    log(f"backup file={target}")
    print(f"Respaldo creado: {target}")


def menu(*, dry_run: bool = False) -> None:
    state = load_state()
    actions = {
        "1": lambda: create_user(state, dry_run=dry_run),
        "2": lambda: list_users(state),
        "3": lambda: info_user(state),
        "4": connected_users,
        "5": lambda: set_password(state, dry_run=dry_run),
        "6": lambda: change_expiry(state, dry_run=dry_run),
        "7": lambda: set_lock(state, locked=True, dry_run=dry_run),
        "8": lambda: set_lock(state, locked=False, dry_run=dry_run),
        "9": lambda: delete_user(state, dry_run=dry_run),
        "10": lambda: backup_accounts(dry_run=dry_run),
    }
    while True:
        print("\n" + "=" * 44)
        print("              userSSH propio")
        print("=" * 44)
        print("1) Crear usuario SSH")
        print("2) Listar usuarios administrados")
        print("3) Ver información de usuario")
        print("4) Ver usuarios conectados")
        print("5) Cambiar contraseña")
        print("6) Cambiar expiración")
        print("7) Bloquear usuario")
        print("8) Desbloquear usuario")
        print("9) Eliminar usuario")
        print("10) Respaldar cuentas")
        print("0) Salir")
        choice = input("Seleccione una opción: ").strip()
        if choice == "0":
            return
        action = actions.get(choice)
        if not action:
            print("Opción inválida.")
            continue
        try:
            action()
        except (ValueError, PermissionError, RuntimeError, OSError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            log(f"error={type(exc).__name__} detail={exc}")
        input("Pulsa Enter para continuar...")


def main() -> int:
    parser = argparse.ArgumentParser(description=APP)
    parser.add_argument("--dry-run", action="store_true", help="no modifica cuentas ni archivos")
    args = parser.parse_args()
    try:
        menu(dry_run=args.dry_run)
        return 0
    except KeyboardInterrupt:
        print("\nCancelado.")
        return 130
    except Exception as exc:
        print(f"Error fatal: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Prueba TCP/HTTP/SSH de varios puertos HCR sin autenticarse ni cambiar el sistema."""
from __future__ import annotations

import argparse
import socket
import sys
from dataclasses import dataclass


@dataclass
class Result:
    port: int
    tcp: bool = False
    http: bool = False
    ssh: bool = False
    http_detail: str = ""
    ssh_detail: str = ""
    error: str = ""


def connect(host: str, port: int, timeout: float) -> socket.socket:
    return socket.create_connection((host, port), timeout=timeout)


def test_http(host: str, port: int, timeout: float) -> tuple[bool, str]:
    request = (
        f"GET / HTTP/1.1\r\nHost: {host}\r\n"
        "User-Agent: hcr-port-test/1.0\r\nConnection: close\r\n\r\n"
    ).encode()
    try:
        with connect(host, port, timeout) as sock:
            sock.settimeout(timeout)
            sock.sendall(request)
            data = sock.recv(4096)
        first = data.splitlines()[0].decode("latin1", "replace") if data else ""
        return first.startswith("HTTP/"), first or "sin respuesta"
    except OSError as exc:
        return False, str(exc)


def test_ssh(host: str, port: int, timeout: float) -> tuple[bool, str]:
    try:
        with connect(host, port, timeout) as sock:
            sock.settimeout(timeout)
            sock.sendall(b"SSH-2.0-hcr-port-test\r\n")
            data = sock.recv(256)
        first = data.splitlines()[0].decode("latin1", "replace") if data else ""
        return first.startswith("SSH-"), first or "sin banner SSH"
    except OSError as exc:
        return False, str(exc)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Comprueba TCP, HTTP y banner SSH en puertos HCR. No autentica ni modifica el sistema."
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host o IP a probar (por defecto: 127.0.0.1)")
    parser.add_argument("--ports", required=True, help="Puertos separados por comas, por ejemplo 80,8080,8443")
    parser.add_argument("--timeout", type=float, default=5.0, help="Tiempo máximo por prueba en segundos")
    args = parser.parse_args()

    try:
        ports = [int(item) for item in args.ports.split(",")]
    except ValueError:
        parser.error("--ports debe contener números separados por comas")
    if not ports or any(port < 1 or port > 65535 for port in ports):
        parser.error("cada puerto debe estar entre 1 y 65535")
    if args.timeout <= 0:
        parser.error("--timeout debe ser mayor que cero")

    results: list[Result] = []
    for port in dict.fromkeys(ports):
        result = Result(port=port)
        try:
            with connect(args.host, port, args.timeout):
                result.tcp = True
        except OSError as exc:
            result.error = str(exc)
        if result.tcp:
            result.http, result.http_detail = test_http(args.host, port, args.timeout)
            result.ssh, result.ssh_detail = test_ssh(args.host, port, args.timeout)
        results.append(result)

    print(f"Host: {args.host}")
    print(f"Puertos: {','.join(str(r.port) for r in results)}")
    print("\nPORT   TCP   HTTP  SSH   DETALLE")
    print("-----  ----  ----  ----  ------------------------------")
    for result in results:
        detail = result.error or f"HTTP={result.http_detail}; SSH={result.ssh_detail}"
        print(
            f"{result.port:<5}  {'OK' if result.tcp else 'FAIL':<4}  "
            f"{'OK' if result.http else 'FAIL':<4}  "
            f"{'OK' if result.ssh else 'FAIL':<4}  {detail}"
        )

    return 0 if all(result.tcp for result in results) else 1


if __name__ == "__main__":
    sys.exit(main())

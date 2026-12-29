#!/usr/bin/env python3
"""Install runtime system libraries required by Playwright's bundled Node driver.

Playwright's official ``playwright install-deps`` handles the browser dependencies.
This script is a small cross-distro safety net for ``libatomic.so.1``, which the
bundled Node binary may need and whose package name differs between distributions.
"""

import ctypes
import os
import shutil
import subprocess
import sys


def libatomic_available() -> bool:
    try:
        ctypes.CDLL("libatomic.so.1")
        return True
    except OSError:
        return False


def run(command, env=None) -> None:
    print(">>", " ".join(command), flush=True)
    subprocess.run(command, check=True, env=env)


def main() -> int:
    if libatomic_available():
        print(">> libatomic.so.1 已可用，跳过系统库安装")
        return 0

    if os.geteuid() != 0:
        print("ERROR: 安装 libatomic 需要 root 权限", file=sys.stderr)
        return 1

    managers = [
        ("apt-get", [["apt-get", "update", "-qq"], ["apt-get", "install", "-y", "--no-install-recommends", "libatomic1"]]),
        ("dnf", [["dnf", "install", "-y", "libatomic"]]),
        ("yum", [["yum", "install", "-y", "libatomic"]]),
        ("microdnf", [["microdnf", "install", "-y", "libatomic"]]),
        ("apk", [["apk", "add", "--no-cache", "libatomic"]]),
        ("zypper", [["zypper", "--non-interactive", "install", "libatomic1"]]),
        ("pacman", [["pacman", "-S", "--noconfirm", "--needed", "gcc-libs"]]),
    ]

    for manager, commands in managers:
        if shutil.which(manager) is None:
            continue
        env = os.environ.copy()
        if manager == "apt-get":
            env["DEBIAN_FRONTEND"] = "noninteractive"
        for command in commands:
            run(command, env=env)
        if libatomic_available():
            print(">> libatomic.so.1 安装完成")
            return 0
        print(f"ERROR: {manager} 安装完成后仍找不到 libatomic.so.1", file=sys.stderr)
        return 1

    print("ERROR: 未找到支持的包管理器（apt-get/dnf/yum/microdnf/apk/zypper/pacman）", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())

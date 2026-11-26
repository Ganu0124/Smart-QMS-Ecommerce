#!/usr/bin/env python3
"""ShopAssure QMS — System Diagnostics and Health Doctor

Performs comprehensive pre-flight and runtime verification of:
1. System runtime environments (Python, Node.js, npm)
2. Virtual environment and Python dependencies
3. Frontend dependencies and build tools
4. Port availability (8000 and 5173) and process inspection
5. SQLite Database file presence, schema integrity, and baseline data
6. Network proxy configuration and loopback accessibility
7. Live server health probing (FastAPI backend and Vite frontend)

Usage:
    python scripts/doctor.py
"""

import sys
import os
import socket
import subprocess
import json
import sqlite3
import shutil
from pathlib import Path

# ANSI Color codes for formatted terminal output
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"

# Enable Windows ANSI colors if on Windows
if os.name == "nt":
    os.system("")

def print_header(title: str):
    print(f"\n{CYAN}{BOLD}=== {title} ==={RESET}")

def report_item(category: str, item: str, status: bool, detail: str = "", remedy: str = ""):
    tag = f"{GREEN}[PASS]{RESET}" if status else f"{RED}[FAIL]{RESET}"
    print(f" {tag} {BOLD}{item}{RESET}: {detail}")
    if not status and remedy:
        print(f"        {YELLOW}Fix:{RESET} {remedy}")
    return status

def report_warn(category: str, item: str, detail: str = "", remedy: str = ""):
    print(f" {YELLOW}[WARN]{RESET} {BOLD}{item}{RESET}: {detail}")
    if remedy:
        print(f"        {YELLOW}Recommendation:{RESET} {remedy}")

def check_command(cmd: list[str]) -> tuple[bool, str]:
    try:
        cmd_exec = cmd[0]
        resolved = shutil.which(cmd_exec)
        actual_cmd = [resolved] + cmd[1:] if resolved else cmd
        proc = subprocess.run(
            actual_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=5,
            shell=(os.name == "nt")
        )
        if proc.returncode == 0:
            return True, proc.stdout.strip()
        return False, proc.stderr.strip() or proc.stdout.strip()
    except Exception as e:
        return False, str(e)

def is_port_in_use(port: int, host: str = "127.0.0.1") -> tuple[bool, int | None]:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        result = s.connect_ex((host, port))
        if result == 0:
            pid = None
            if os.name == "nt":
                try:
                    out = subprocess.check_output(
                        f"netstat -ano | findstr :{port}",
                        shell=True,
                        text=True,
                        stderr=subprocess.DEVNULL
                    )
                    for line in out.strip().splitlines():
                        parts = line.split()
                        if len(parts) >= 5 and "LISTENING" in parts:
                            pid = int(parts[-1])
                            break
                except Exception:
                    pass
            return True, pid
        return False, None

def http_get(url: str, timeout: float = 2.0) -> tuple[bool, int, str]:
    # Bypass system proxies for loopback diagnostics
    no_proxy_orig = os.environ.get("NO_PROXY")
    os.environ["NO_PROXY"] = "127.0.0.1,localhost"
    os.environ["no_proxy"] = "127.0.0.1,localhost"
    try:
        import urllib.request
        import urllib.error
        req = urllib.request.Request(url, headers={"User-Agent": "ShopAssure-Doctor/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            content = resp.read().decode("utf-8", errors="replace")
            return True, resp.status, content
    except urllib.error.HTTPError as e:
        return False, e.code, str(e)
    except Exception as e:
        return False, 0, str(e)
    finally:
        if no_proxy_orig is not None:
            os.environ["NO_PROXY"] = no_proxy_orig
        else:
            os.environ.pop("NO_PROXY", None)

def main():
    root_dir = Path(__file__).resolve().parent.parent
    backend_dir = root_dir / "backend"
    frontend_dir = root_dir / "frontend"

    print("=" * 64)
    print(f"{CYAN}{BOLD}  ShopAssure QMS — System Diagnostics & Health Check{RESET}")
    print("=" * 64)
    print(f" Project Root: {root_dir}")
    print(f" Working Dir:  {Path.cwd()}")

    passes = 0
    failures = 0
    warnings = 0

    # -------------------------------------------------------------
    # 1. Runtimes: Python, Node.js, npm
    # -------------------------------------------------------------
    print_header("1. Runtimes & Tooling")
    py_ver = sys.version_info
    py_ok = (py_ver.major == 3 and py_ver.minor >= 10)
    py_detail = f"Python {py_ver.major}.{py_ver.minor}.{py_ver.micro} ({sys.executable})"
    if report_item("Runtime", "Python Version (>= 3.10)", py_ok, py_detail, "Install Python 3.10 or newer from python.org"):
        passes += 1
    else:
        failures += 1

    node_ok, node_out = check_command(["node", "--version"])
    if node_ok:
        v_str = node_out.lstrip("v").split(".")[0]
        try:
            major = int(v_str)
            node_ver_ok = major >= 18
        except ValueError:
            node_ver_ok = True
        node_detail = f"Node.js {node_out}"
        if report_item("Runtime", "Node.js Version (>= 18)", node_ver_ok, node_detail, "Install Node.js 18+ LTS from nodejs.org"):
            passes += 1
        else:
            failures += 1
    else:
        failures += 1
        report_item("Runtime", "Node.js Installed", False, f"Not found: {node_out}", "Install Node.js 18+ from nodejs.org and ensure 'node' is in PATH")

    npm_ok, npm_out = check_command(["npm", "--version"])
    if npm_ok:
        passes += 1
        report_item("Runtime", "npm Package Manager", True, f"npm {npm_out}")
    else:
        failures += 1
        report_item("Runtime", "npm Package Manager", False, f"Not found: {npm_out}", "Ensure npm is installed with Node.js and present in PATH")

    # -------------------------------------------------------------
    # 2. Virtual Environment & Python Dependencies
    # -------------------------------------------------------------
    print_header("2. Virtual Environment & Backend Dependencies")
    venv_dir = root_dir / "venv"
    if os.name == "nt":
        venv_py = venv_dir / "Scripts" / "python.exe"
    else:
        venv_py = venv_dir / "bin" / "python"

    venv_ok = venv_py.exists()
    if report_item("Venv", "Virtual Environment (venv)", venv_ok, str(venv_py) if venv_ok else f"Missing at {venv_py}", "Create venv: python -m venv venv && .\\venv\\Scripts\\pip install -r backend\\requirements.txt"):
        passes += 1
    else:
        failures += 1

    # Check backend required modules
    required_modules = [
        ("fastapi", "fastapi"),
        ("uvicorn", "uvicorn"),
        ("sqlalchemy", "sqlalchemy"),
        ("pydantic", "pydantic"),
        ("email_validator", "email-validator"),
        ("multipart", "python-multipart"),
        ("jwt", "pyjwt[crypto]"),
        ("argon2", "argon2-cffi"),
        ("bcrypt", "bcrypt"),
        ("dotenv", "python-dotenv"),
        ("openpyxl", "openpyxl"),
        ("et_xmlfile", "et-xmlfile"),
        ("reportlab", "reportlab"),
        ("pytest", "pytest"),
        ("httpx", "httpx"),
        ("aiofiles", "aiofiles"),
        ("docx", "python-docx"),
    ]

    missing_modules = []
    for mod_import, mod_pkg in required_modules:
        try:
            __import__(mod_import)
        except ImportError:
            missing_modules.append(mod_pkg)

    if not missing_modules:
        passes += 1
        report_item("Dependencies", "Backend Dependencies", True, f"All {len(required_modules)} required libraries present")
    else:
        failures += 1
        report_item(
            "Dependencies",
            "Backend Dependencies",
            False,
            f"Missing {len(missing_modules)} packages: {', '.join(missing_modules)}",
            f"Run: .\\venv\\Scripts\\pip install -r backend\\requirements.txt"
        )

    # -------------------------------------------------------------
    # 3. Frontend Dependencies & Build Tools
    # -------------------------------------------------------------
    print_header("3. Frontend Dependencies & Packages")
    fe_pkg_json = frontend_dir / "package.json"
    fe_node_modules = frontend_dir / "node_modules"

    if report_item("Frontend", "Frontend package.json", fe_pkg_json.exists(), str(fe_pkg_json)):
        passes += 1
    else:
        failures += 1

    if fe_node_modules.exists() and (fe_node_modules / ".bin").exists():
        passes += 1
        report_item("Frontend", "Frontend node_modules", True, f"Installed at {fe_node_modules}")
    else:
        failures += 1
        report_item("Frontend", "Frontend node_modules", False, "node_modules missing or incomplete", "Run: cd frontend && npm install")

    # -------------------------------------------------------------
    # 4. Database File, Schema Integrity & Baseline Data
    # -------------------------------------------------------------
    print_header("4. SQLite Database & Governance Records")
    db_file = backend_dir / "smart_qms.db"

    if not db_file.exists():
        # Check if auto-init works
        report_warn("Database", "Database File", f"File does not exist yet at {db_file}. Attempting auto-initialization...")
        try:
            sys.path.insert(0, str(backend_dir))
            from app.database.init_db import init_db
            init_db()
            db_created = db_file.exists()
        except Exception as e:
            db_created = False
            failures += 1
            report_item("Database", "Database Auto-Creation", False, str(e), "Run: cd backend && python -m app.database.init_db")
    else:
        db_created = True

    if db_created:
        try:
            conn = sqlite3.connect(str(db_file))
            cursor = conn.cursor()
            
            # 1. Integrity check
            cursor.execute("PRAGMA integrity_check;")
            integrity = cursor.fetchone()[0]
            if integrity == "ok":
                passes += 1
                report_item("Database", "SQLite PRAGMA Integrity Check", True, "ok")
            else:
                failures += 1
                report_item("Database", "SQLite PRAGMA Integrity Check", False, integrity, "Re-seed DB: cd backend && python -m app.database.init_db --reset")

            # 2. Count tables
            cursor.execute("SELECT count(*) FROM sqlite_master WHERE type='table';")
            table_count = cursor.fetchone()[0]
            if table_count >= 20:
                passes += 1
                report_item("Database", "Database Schema Tables", True, f"{table_count} tables detected")
            else:
                failures += 1
                report_item("Database", "Database Schema Tables", False, f"Only {table_count} tables found (expected >= 20)", "Run: cd backend && python -m app.database.init_db")

            # 3. Check Users table
            cursor.execute("SELECT count(*) FROM users;")
            user_count = cursor.fetchone()[0]
            if user_count >= 4:
                passes += 1
                report_item("Database", "Seeded Quality Accounts", True, f"{user_count} accounts found")
            else:
                failures += 1
                report_item("Database", "Seeded Quality Accounts", False, f"Only {user_count} users found", "Run: cd backend && python -m app.database.init_db")

            # 4. Check Defect Classification sub_type column
            cursor.execute("PRAGMA table_info(defects);")
            defect_cols = [row[1] for row in cursor.fetchall()]
            has_subtype = "sub_type" in defect_cols
            if report_item("Database", "Transaction Defect Taxonomy Column ('sub_type')", has_subtype, "Present in defects table" if has_subtype else "Missing", "Run: cd backend && python -m app.database.init_db"):
                passes += 1
            else:
                failures += 1

            conn.close()
        except Exception as e:
            failures += 1
            report_item("Database", "Database Connection", False, str(e), "Run: cd backend && python -m app.database.init_db --reset")

    # -------------------------------------------------------------
    # 5. Network, Proxy & Loopback Inspection
    # -------------------------------------------------------------
    print_header("5. Network & Proxy Configuration")
    http_proxy = os.environ.get("HTTP_PROXY") or os.environ.get("http_proxy")
    https_proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    no_proxy = os.environ.get("NO_PROXY") or os.environ.get("no_proxy") or ""

    if http_proxy or https_proxy:
        proxy_val = http_proxy or https_proxy
        has_loopback_exempt = "127.0.0.1" in no_proxy and "localhost" in no_proxy
        if has_loopback_exempt:
            passes += 1
            report_item("Proxy", "Proxy & NO_PROXY Bypass", True, f"Proxy active ({proxy_val}), loopback exempted in NO_PROXY")
        else:
            warnings += 1
            report_warn(
                "Proxy",
                "Proxy Configured Without Loopback Bypass",
                f"Proxy is '{proxy_val}' but NO_PROXY is '{no_proxy}'. This can intercept local 127.0.0.1 requests!",
                "Set environment variable: NO_PROXY=127.0.0.1,localhost"
            )
    else:
        passes += 1
        report_item("Proxy", "Proxy Configuration", True, "No system proxy intercepting local requests")

    # Test loopback socket binding
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as test_sock:
            test_sock.bind(("127.0.0.1", 0))
            ephemeral_port = test_sock.getsockname()[1]
            passes += 1
            report_item("Network", "Loopback Socket Binding", True, f"Successfully bound ephemeral port {ephemeral_port}")
    except Exception as e:
        failures += 1
        report_item("Network", "Loopback Socket Binding", False, str(e), "Check firewall or Windows loopback network adapters")

    # -------------------------------------------------------------
    # 6. Port Availability & Live Service Checks
    # -------------------------------------------------------------
    print_header("6. Port Status & Live Services")

    # Backend Port 8000
    b_used, b_pid = is_port_in_use(8000)
    if b_used:
        # Check if it is a healthy ShopAssure backend
        ok, code, body = http_get("http://127.0.0.1:8000/api/health")
        if ok and "healthy" in body:
            passes += 1
            report_item("Ports", "Backend Service on Port 8000", True, f"Active and healthy (PID: {b_pid})")
        else:
            warnings += 1
            report_warn("Ports", "Port 8000 Occupied", f"Occupied by process PID {b_pid}, but not responding healthy to /api/health", f"Stop existing process: Stop-Process -Id {b_pid} -Force (PowerShell) or taskkill /PID {b_pid} /F")
    else:
        passes += 1
        report_item("Ports", "Backend Port 8000", True, "Free and ready to bind")

    # Frontend Port 5173
    f_used, f_pid = is_port_in_use(5173)
    if f_used:
        ok, code, body = http_get("http://127.0.0.1:5173/")
        if ok and ("ShopAssure" in body or "Vite" in body or code == 200):
            passes += 1
            report_item("Ports", "Frontend Service on Port 5173", True, f"Active and reachable (PID: {f_pid})")
        else:
            warnings += 1
            report_warn("Ports", "Port 5173 Occupied", f"Occupied by process PID {f_pid}", f"Stop existing process: Stop-Process -Id {f_pid} -Force (PowerShell) or taskkill /PID {f_pid} /F")
    else:
        passes += 1
        report_item("Ports", "Frontend Port 5173", True, "Free and ready to bind")

    # -------------------------------------------------------------
    # Summary
    # -------------------------------------------------------------
    print("\n" + "=" * 64)
    if failures == 0:
        print(f"{GREEN}{BOLD}  RESULT: ALL DIAGNOSTIC CHECKS PASSED ({passes} passed, {warnings} warnings){RESET}")
        print("  ShopAssure QMS is fully configured and ready to run.")
        print(f"  To start the application: {BOLD}npm start{RESET}")
    else:
        print(f"{RED}{BOLD}  RESULT: {failures} CHECKS FAILED ({passes} passed, {warnings} warnings){RESET}")
        print("  Please apply the suggested fixes above before running 'npm start'.")
    print("=" * 64 + "\n")

    return 0 if failures == 0 else 1

if __name__ == "__main__":
    sys.exit(main())

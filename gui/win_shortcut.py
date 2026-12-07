"""Windows üzerinde başlatıcı ve kısayol (.lnk) oluşturma yardımcısı."""

from __future__ import annotations

import base64
import ctypes
import ntpath
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

SHORTCUT_TITLE = "Yeni Ufuklar - YouTube İndirici"
SHORTCUT_FILENAME = f"{SHORTCUT_TITLE}.lnk"
VBS_LAUNCHER_NAME = "yt-dlp-gui.vbs"

FOLDERID_DESKTOP = "{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}"
FOLDERID_PROGRAMS = "{A77F5D77-2E2B-44C3-A6A2-ABA601054A51}"


def sanitize_cli_path(raw: str) -> Path:
    """Komut satırından gelen yoldaki tırnak ve sondaki ters eğik çizgileri temizler."""
    cleaned = raw.strip().strip('"').strip()
    while len(cleaned) > 3 and cleaned.endswith(("\\", "/")):
        cleaned = cleaned[:-1]
    return Path(cleaned)


def write_vbs_launcher(install_dir: Path) -> Path:
    """Saf ASCII ve kendini konumlandıran yt-dlp-gui.vbs başlatıcısını yazar."""
    install_dir.mkdir(parents=True, exist_ok=True)
    vbs_path = install_dir / VBS_LAUNCHER_NAME
    content = (
        'Set fso = CreateObject("Scripting.FileSystemObject")\r\n'
        'Set WshShell = CreateObject("WScript.Shell")\r\n'
        'appDir = fso.GetParentFolderName(WScript.ScriptFullName)\r\n'
        'WshShell.CurrentDirectory = appDir\r\n'
        'pyw = fso.BuildPath(appDir, ".venv\\Scripts\\pythonw.exe")\r\n'
        'If Not fso.FileExists(pyw) Then pyw = "pythonw.exe"\r\n'
        'WshShell.Run """" & pyw & """ -m gui", 0, False\r\n'
    )
    vbs_path.write_bytes(content.encode("ascii"))
    return vbs_path


def write_batch_launchers(install_dir: Path) -> tuple[Path, Path]:
    """Kurulum klasörüne yt-dlp-gui.bat ve update.bat dosyalarını CRLF ile yazar."""
    install_dir.mkdir(parents=True, exist_ok=True)
    gui_bat = install_dir / "yt-dlp-gui.bat"
    update_bat = install_dir / "update.bat"

    gui_content = (
        "@echo off\r\n"
        'cd /d "%~dp0"\r\n'
        'if exist ".venv\\Scripts\\python.exe" (\r\n'
        '  ".venv\\Scripts\\python.exe" -m gui %*\r\n'
        ") else (\r\n"
        "  py -3 -m gui %* 2>nul || python -m gui %*\r\n"
        ")\r\n"
    )
    update_content = (
        "@echo off\r\n"
        'cd /d "%~dp0"\r\n'
        'if exist ".venv\\Scripts\\python.exe" (\r\n'
        '  ".venv\\Scripts\\python.exe" gui\\update.py %*\r\n'
        ") else (\r\n"
        "  py -3 gui\\update.py %* 2>nul || python gui\\update.py %*\r\n"
        ")\r\n"
        "pause\r\n"
    )
    gui_bat.write_bytes(gui_content.encode("ascii"))
    update_bat.write_bytes(update_content.encode("ascii"))
    return gui_bat, update_bat


def resolve_launcher_target(install_dir: Path) -> tuple[str, str]:
    """Kısayolun doğrudan çalıştıracağı Pythonw ikilisini ve argümanını döndürür."""
    venv_pyw = install_dir / ".venv" / "Scripts" / "pythonw.exe"
    if venv_pyw.is_file():
        return str(venv_pyw), "-m gui"

    venv_py = install_dir / ".venv" / "Scripts" / "python.exe"
    if venv_py.is_file():
        return str(venv_py), "-m gui"

    sys_py = Path(sys.executable)
    sys_pyw = sys_py.with_name("pythonw.exe")
    if sys_pyw.is_file():
        return str(sys_pyw), "-m gui"

    return str(sys_py), "-m gui"


def _sh_get_known_folder(guid_str: str) -> Path | None:
    """Windows SHGetKnownFolderPath API ile özel klasör yolunu çözer."""
    if sys.platform != "win32":
        return None
    try:
        guid_buf = ctypes.create_string_buffer(uuid.UUID(guid_str).bytes_le, 16)
        path_ptr = ctypes.c_wchar_p()
        hr = ctypes.windll.shell32.SHGetKnownFolderPath(  # type: ignore[attr-defined]
            ctypes.byref(guid_buf),
            0,
            None,
            ctypes.byref(path_ptr),
        )
        if hr == 0 and path_ptr.value:
            resolved = Path(path_ptr.value)
            ctypes.windll.ole32.CoTaskMemFree(path_ptr)  # type: ignore[attr-defined]
            return resolved
    except Exception:
        return None
    return None


def _read_explorer_folder_registry(value_name: str) -> list[Path]:
    """Explorer Shell Folders kayıt defteri anahtarlarından klasör yollarını okur."""
    if sys.platform != "win32":
        return []
    import winreg

    results: list[Path] = []
    subkeys = (
        r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
        r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders",
    )
    for subkey in subkeys:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, subkey) as key:
                raw_val, _ = winreg.QueryValueEx(key, value_name)
                if isinstance(raw_val, str) and raw_val.strip():
                    expanded = os.path.expandvars(raw_val.strip())
                    results.append(Path(expanded))
        except OSError:
            continue
    return results


def resolve_windows_desktop_dir() -> Path | None:
    """D: gibi başka sürücüye taşınmış veya OneDrive altındaki Masaüstü klasörünü bulur."""
    candidates: list[Path] = []
    known = _sh_get_known_folder(FOLDERID_DESKTOP)
    if known is not None:
        candidates.append(known)
    candidates.extend(_read_explorer_folder_registry("Desktop"))
    candidates.append(Path.home() / "Desktop")

    for cand in candidates:
        try:
            if cand.is_dir():
                return cand
        except OSError:
            continue
    return None


def resolve_windows_start_menu_dir() -> Path | None:
    """Windows Başlat Menüsü Programlar klasörünü bulur."""
    candidates: list[Path] = []
    known = _sh_get_known_folder(FOLDERID_PROGRAMS)
    if known is not None:
        candidates.append(known)
    candidates.extend(_read_explorer_folder_registry("Programs"))

    for cand in candidates:
        try:
            if cand.is_dir():
                return cand
        except OSError:
            continue
    return None


def _ps_single_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def build_shortcut_powershell(
    targets: list[tuple[str, Path]],
    install_dir: Path,
    target_exe: str,
    target_args: str,
    include_ps_desktop_fallback: bool = True,
) -> str:
    """PowerShell -EncodedCommand ile .lnk kısayolları oluşturan betiği üretir."""
    lines = [
        "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8",
        "$ErrorActionPreference = 'Stop'",
        "$sh = New-Object -ComObject WScript.Shell",
        f"$workDir = {_ps_single_quote(str(install_dir))}",
        f"$targetExe = {_ps_single_quote(target_exe)}",
        f"$targetArgs = {_ps_single_quote(target_args)}",
        f"$shortcutName = {_ps_single_quote(SHORTCUT_FILENAME)}",
        f"$shortcutDesc = {_ps_single_quote(SHORTCUT_TITLE)}",
        '$iconLoc = "$env:SystemRoot\\System32\\shell32.dll,115"',
        "$entries = @(",
    ]

    for label, target_dir in targets:
        lnk_path = ntpath.join(str(target_dir), SHORTCUT_FILENAME)
        lines.append(
            f"  @{{ Label = {_ps_single_quote(label)}; Path = {_ps_single_quote(lnk_path)} }}"
        )
    lines.append(")")

    if include_ps_desktop_fallback and not any(lbl == "Masaüstü" for lbl, _ in targets):
        lines.extend([
            "$psDesktop = [Environment]::GetFolderPath('Desktop')",
            "if ($psDesktop -and (Test-Path -LiteralPath $psDesktop)) {",
            "  $entries += @{ Label = 'Masaüstü'; Path = (Join-Path $psDesktop $shortcutName) }",
            "}",
        ])

    lines.extend([
        "foreach ($e in $entries) {",
        "  try {",
        "    $lnk = $sh.CreateShortcut($e.Path)",
        "    $lnk.TargetPath = $targetExe",
        "    $lnk.Arguments = $targetArgs",
        "    $lnk.WorkingDirectory = $workDir",
        "    $lnk.IconLocation = $iconLoc",
        "    $lnk.Description = $shortcutDesc",
        "    $lnk.Save()",
        "    if (Test-Path -LiteralPath $e.Path) {",
        '      Write-Output ("OK|" + $e.Label + "|" + $e.Path)',
        "    } else {",
        '      Write-Output ("ERR|" + $e.Label + "|" + $e.Path + "|Dosya olusturulamadi")',
        "    }",
        "  } catch {",
        '    Write-Output ("ERR|" + $e.Label + "|" + $e.Path + "|" + $_.Exception.Message)',
        "  }",
        "}",
    ])
    return "\n".join(lines) + "\n"


def encode_powershell_command(script: str) -> str:
    """PowerShell betiğini UTF-16LE Base64 (-EncodedCommand) biçimine çevirir."""
    return base64.b64encode(script.encode("utf-16-le")).decode("ascii")


def _vbs_escape(value: str) -> str:
    return value.replace('"', '""')


def build_shortcut_vbs(
    target_dirs: list[Path],
    install_dir: Path,
    target_exe: str | None = None,
    target_args: str | None = None,
) -> str:
    """Yedek olarak cscript.exe ile .lnk kısayolu üreten VBScript kodunu oluşturur."""
    app_dir_str = str(install_dir)
    if target_exe is None:
        vbs_launcher = ntpath.join(app_dir_str, VBS_LAUNCHER_NAME)
        exe_expr = 'sh.ExpandEnvironmentStrings("%SystemRoot%\\System32\\wscript.exe")'
        args_expr = f'"//B ""{_vbs_escape(vbs_launcher)}"""'
    else:
        exe_expr = f'"{_vbs_escape(target_exe)}"'
        args_expr = f'"{_vbs_escape(target_args or "")}"'

    lines = [
        "On Error Resume Next",
        'Set fso = CreateObject("Scripting.FileSystemObject")',
        'Set sh = CreateObject("WScript.Shell")',
        f"targetExe = {exe_expr}",
        f"targetArgs = {args_expr}",
        'iconLoc = sh.ExpandEnvironmentStrings("%SystemRoot%\\System32\\shell32.dll") & ",115"',
        f'appDir = "{_vbs_escape(app_dir_str)}"',
        f'appTitle = "{_vbs_escape(SHORTCUT_TITLE)}"',
    ]

    for idx, target_dir in enumerate(target_dirs):
        lnk_path = ntpath.join(str(target_dir), SHORTCUT_FILENAME)
        var = f"lnk{idx}"
        lines.extend([
            "Err.Clear",
            f'Set {var} = sh.CreateShortcut("{_vbs_escape(lnk_path)}")',
            f"{var}.TargetPath = targetExe",
            f"{var}.Arguments = targetArgs",
            f"{var}.WorkingDirectory = appDir",
            f"{var}.IconLocation = iconLoc",
            f"{var}.Description = appTitle",
            f"{var}.Save",
            f'If Err.Number = 0 And fso.FileExists("{_vbs_escape(lnk_path)}") Then',
            f'  WScript.Echo "OK|{_vbs_escape(lnk_path)}"',
            "Else",
            f'  WScript.Echo "ERR|{_vbs_escape(lnk_path)}|" & Err.Description',
            "End If",
        ])

    return "\r\n".join(lines) + "\r\n"


def _run_powershell_shortcuts(
    targets: list[tuple[str, Path]],
    install_dir: Path,
    target_exe: str,
    target_args: str,
) -> tuple[bool, list[str], str]:
    """PowerShell -EncodedCommand ile kısayolları oluşturmayı dener."""
    ps_exe = os.path.expandvars(r"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe")
    if not Path(ps_exe).is_file():
        ps_exe = shutil.which("powershell.exe") or shutil.which("powershell") or ""
    if not ps_exe:
        return False, [], "powershell.exe bulunamadı"

    script = build_shortcut_powershell(targets, install_dir, target_exe, target_args)
    encoded = encode_powershell_command(script)

    try:
        res = subprocess.run(
            [ps_exe, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand", encoded],
            capture_output=True,
            timeout=25,
        )
    except Exception as exc:
        return False, [], str(exc)

    stdout = res.stdout.decode("utf-8", errors="replace")
    stderr = res.stderr.decode("utf-8", errors="replace").strip()
    lines = [line.strip() for line in stdout.splitlines() if line.strip()]
    ok_any = any(line.startswith("OK|") for line in lines)
    return ok_any and res.returncode == 0, lines, stderr


def _run_vbs_shortcuts(
    targets: list[tuple[str, Path]],
    install_dir: Path,
    target_exe: str,
    target_args: str,
) -> tuple[bool, list[str], str]:
    """Yedek olarak cscript.exe + UTF-16 BOM VBScript ile kısayolları oluşturur."""
    vbs_code = build_shortcut_vbs(
        [p for _, p in targets],
        install_dir,
        target_exe=target_exe,
        target_args=target_args,
    )

    fd, raw_vbs = tempfile.mkstemp(prefix="mcd_yt_lnk_", suffix=".vbs")
    os.close(fd)
    tmp_vbs = Path(raw_vbs)
    try:
        # write_bytes ile \r\n bozulmadan UTF-16 BOM olarak yazılır
        tmp_vbs.write_bytes(vbs_code.encode("utf-16"))
        cscript_exe = os.path.expandvars(r"%SystemRoot%\System32\cscript.exe")
        if not Path(cscript_exe).is_file():
            cscript_exe = shutil.which("cscript.exe") or "cscript.exe"

        res = subprocess.run(
            [cscript_exe, "//nologo", str(tmp_vbs)],
            capture_output=True,
            timeout=20,
        )
        stdout = res.stdout.decode("mbcs" if sys.platform == "win32" else "utf-8", errors="replace")
        stderr = res.stderr.decode("mbcs" if sys.platform == "win32" else "utf-8", errors="replace").strip()
        lines = [line.strip() for line in stdout.splitlines() if line.strip()]

        tagged: list[str] = []
        for idx, line in enumerate(lines):
            label = targets[idx][0] if idx < len(targets) else "Kısayol"
            parts = line.split("|", 2)
            if parts[0] == "OK" and len(parts) >= 2:
                tagged.append(f"OK|{label}|{parts[1]}")
            elif parts[0] == "ERR" and len(parts) >= 3:
                tagged.append(f"ERR|{label}|{parts[1]}|{parts[2]}")
            else:
                tagged.append(line)
        ok_any = any(item.startswith("OK|") for item in tagged)
        return ok_any, tagged, stderr
    except Exception as exc:
        return False, [], str(exc)
    finally:
        if tmp_vbs.exists():
            try:
                tmp_vbs.unlink()
            except OSError:
                pass


def create_shortcuts(install_dir: Path) -> int:
    """Kurulum klasörüne, Masaüstüne ve Başlat Menüsüne başlatıcı/kısayolları oluşturur."""
    resolved_install = install_dir.resolve()
    write_vbs_launcher(resolved_install)
    write_batch_launchers(resolved_install)

    if sys.platform != "win32":
        print(f"Başlatıcılar oluşturuldu: {resolved_install / VBS_LAUNCHER_NAME}")
        return 0

    target_exe, target_args = resolve_launcher_target(resolved_install)

    targets: list[tuple[str, Path]] = [("Kurulum klasörü", resolved_install)]
    desktop_dir = resolve_windows_desktop_dir()
    if desktop_dir is not None and desktop_dir.resolve() != resolved_install:
        targets.append(("Masaüstü", desktop_dir))
    start_menu_dir = resolve_windows_start_menu_dir()
    if start_menu_dir is not None and start_menu_dir.resolve() not in {p.resolve() for _, p in targets}:
        targets.append(("Başlat Menüsü", start_menu_dir))

    ok, lines, err_text = _run_powershell_shortcuts(targets, resolved_install, target_exe, target_args)
    if not ok:
        ok_vbs, lines_vbs, err_vbs = _run_vbs_shortcuts(targets, resolved_install, target_exe, target_args)
        if ok_vbs or lines_vbs:
            lines = lines_vbs
            err_text = err_vbs
        elif err_vbs:
            err_text = f"{err_text} | VBS: {err_vbs}".strip(" |")

    exit_code = 0
    created_labels: set[str] = set()
    for line in lines:
        parts = line.split("|", 3)
        if parts[0] == "OK" and len(parts) >= 3:
            created_labels.add(parts[1])
            print(f"{parts[1]} kısayolu oluşturuldu: {parts[2]}")
        elif parts[0] == "ERR" and len(parts) >= 4:
            print(f"[UYARI] {parts[1]} kısayolu oluşturulamadı ({parts[2]}): {parts[3]}")
            if parts[1] in ("Kurulum klasörü", "Masaüstü"):
                exit_code = 1
        else:
            print(line)

    if "Kurulum klasörü" not in created_labels:
        print(f"[UYARI] Kurulum klasöründe kısayol doğrulanamadı: {resolved_install}")
        exit_code = 1
    if "Masaüstü" not in created_labels:
        print("[UYARI] Masaüstü kısayolu oluşturulamadı; kurulum klasöründeki kısayolu kopyalayabilirsiniz.")
    if err_text and not created_labels:
        print(f"[UYARI] Kısayol oluşturma hatası: {err_text}")

    return exit_code


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        print("Kullanım: python -m gui.win_shortcut <kurulum_klasoru>", file=sys.stderr)
        return 1
    return create_shortcuts(sanitize_cli_path(args[0]))


if __name__ == "__main__":
    raise SystemExit(main())

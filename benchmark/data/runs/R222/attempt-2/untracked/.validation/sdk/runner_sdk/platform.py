"""Operating-system boundaries. No account, repository or application policy.

Credentials: native user stores only; unsupported systems fail closed.
Windows daemon: per-user Task Scheduler at logon, never a privileged service.
"""
import contextlib
import ctypes
import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys
import tempfile


def data_home():
    if os.environ.get('RUNNER_HOME'):
        return Path(os.environ['RUNNER_HOME'])
    if sys.platform == 'win32':
        return Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData/Local')) / 'runner'
    if sys.platform == 'darwin':
        return Path.home() / 'Library/Application Support/runner'
    return Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local/share')) / 'runner'


def process_options():
    return {'creationflags': getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0x200)} if sys.platform == 'win32' else {'start_new_session': True}


def kill_tree(pid):
    if sys.platform == 'win32':
        p = subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'], capture_output=True, timeout=30)
        if p.returncode not in (0, 128):
            raise OSError(f'taskkill failed ({p.returncode})')
    else:
        import signal
        os.killpg(pid, signal.SIGKILL)


def process_identity(pid):
    """Creation fingerprint; None is unknown, never proof of ownership."""
    if sys.platform == 'win32':
        from ctypes import wintypes
        api = ctypes.WinDLL('kernel32', use_last_error=True)
        api.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        api.OpenProcess.restype = wintypes.HANDLE
        api.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
        api.GetProcessTimes.restype = wintypes.BOOL
        api.CloseHandle.argtypes = [wintypes.HANDLE]
        api.CloseHandle.restype = wintypes.BOOL
        handle = api.OpenProcess(0x1000, False, pid)
        if not handle:
            return None
        try:
            times = [wintypes.FILETIME() for _ in range(4)]
            if not api.GetProcessTimes(handle, *(ctypes.byref(t) for t in times)):
                return None
            return 'windows:' + str((times[0].dwHighDateTime << 32) | times[0].dwLowDateTime)
        finally:
            api.CloseHandle(handle)
    try:
        # Linux start ticks provide finer identity than ps's second precision.
        if sys.platform.startswith('linux'):
            stat = Path(f'/proc/{pid}/stat').read_text()
            return 'linux:' + stat.rsplit(')', 1)[1].split()[19]
        p = subprocess.run(['ps', '-p', str(pid), '-o', 'lstart='], capture_output=True, text=True, timeout=10)
        return 'posix:' + p.stdout.strip() if p.returncode == 0 and p.stdout.strip() else None
    except (OSError, subprocess.TimeoutExpired, IndexError):
        return None


def process_alive(pid):
    if sys.platform == 'win32':
        # os.kill(pid, 0) calls TerminateProcess on Windows for non-console signals.
        from ctypes import wintypes
        api = ctypes.WinDLL('kernel32', use_last_error=True)
        api.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        api.OpenProcess.restype = wintypes.HANDLE
        api.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        api.GetExitCodeProcess.restype = wintypes.BOOL
        api.CloseHandle.argtypes = [wintypes.HANDLE]
        api.CloseHandle.restype = wintypes.BOOL
        handle = api.OpenProcess(0x1000, False, pid)
        if not handle:
            error = ctypes.get_last_error()
            if error == 87:
                return False
            if error == 5:
                return True
            raise ctypes.WinError(error)
        try:
            code = wintypes.DWORD()
            if not api.GetExitCodeProcess(handle, ctypes.byref(code)):
                raise ctypes.WinError(ctypes.get_last_error())
            return code.value == 259
        finally:
            api.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


@contextlib.contextmanager
def file_lock(path):
    """Exclusive nonblocking lock, held by an open file (never unlink the lock)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+b') as handle:
        if sys.platform == 'win32':
            import msvcrt
            handle.seek(0, 2)
            if not handle.tell():
                handle.write(b'\0'); handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            try:
                yield handle
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                yield handle
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)


def credential(service, account='personal', *, value=None, delete=False):
    """Read, write or delete a UTF-8 secret. Missing reads return None.

    Windows target is service/account; macOS retains the historical service/account pair.
    Never falls back to plaintext. Writes require an explicit value.
    """
    if delete and value is not None:
        raise ValueError('choose write or delete')
    if sys.platform == 'darwin':
        op = ['delete-generic-password'] if delete else (['add-generic-password', '-U'] if value is not None else ['find-generic-password'])
        args = ['security', *op, '-s', service, '-a', account]
        args += ['-w', value] if value is not None else ([] if delete else ['-w'])
        p = subprocess.run(args, capture_output=True, text=True, timeout=10)
        if p.returncode == 44:
            return None
        if p.returncode:
            raise OSError(f'keychain operation failed ({p.returncode})')
        return p.stdout.strip() if value is None and not delete else None
    if sys.platform != 'win32':
        raise NotImplementedError('native credential storage requires macOS or Windows')
    from ctypes import wintypes
    class Credential(ctypes.Structure):
        _fields_ = [('Flags', wintypes.DWORD), ('Type', wintypes.DWORD), ('TargetName', wintypes.LPWSTR),
                    ('Comment', wintypes.LPWSTR), ('LastWritten', wintypes.FILETIME), ('CredentialBlobSize', wintypes.DWORD),
                    ('CredentialBlob', ctypes.POINTER(ctypes.c_ubyte)), ('Persist', wintypes.DWORD),
                    ('AttributeCount', wintypes.DWORD), ('Attributes', ctypes.c_void_p),
                    ('TargetAlias', wintypes.LPWSTR), ('UserName', wintypes.LPWSTR)]
    api = ctypes.WinDLL('Advapi32', use_last_error=True)
    ptr = ctypes.POINTER(Credential)
    api.CredReadW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(ptr)]
    api.CredReadW.restype = wintypes.BOOL
    api.CredWriteW.argtypes = [ptr, wintypes.DWORD]
    api.CredWriteW.restype = wintypes.BOOL
    api.CredDeleteW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD]
    api.CredDeleteW.restype = wintypes.BOOL
    api.CredFree.argtypes = [ctypes.c_void_p]
    api.CredFree.restype = None
    target = service + '/' + account
    if delete:
        ok = api.CredDeleteW(target, 1, 0)
    elif value is not None:
        raw = value.encode('utf-8')
        if len(raw) > 2560:
            raise ValueError('credential exceeds Windows 2560-byte limit')
        blob = (ctypes.c_ubyte * len(raw)).from_buffer_copy(raw)
        cred = Credential(Type=1, TargetName=target, CredentialBlobSize=len(raw), CredentialBlob=blob,
                          Persist=2, UserName=account)
        ok = api.CredWriteW(ctypes.byref(cred), 0)
    else:
        result = ptr()
        ok = api.CredReadW(target, 1, 0, ctypes.byref(result))
        if ok:
            try:
                return ctypes.string_at(result.contents.CredentialBlob, result.contents.CredentialBlobSize).decode('utf-8')
            finally:
                api.CredFree(result)
    if not ok and ctypes.get_last_error() != 1168:
        raise ctypes.WinError(ctypes.get_last_error())
    return None


def service_definition(label, argv, cwd, log_path):
    """Return native per-user daemon definition bytes; argv contains no secrets."""
    if not re.fullmatch(r'[A-Za-z0-9_.-]+', label) or not argv:
        raise ValueError('invalid service label or empty command')
    if sys.platform == 'darwin':
        return plistlib.dumps(dict(Label=label, ProgramArguments=list(map(str, argv)), WorkingDirectory=str(cwd),
                                   RunAtLoad=True, KeepAlive=True, StandardOutPath=str(log_path), StandardErrorPath=str(log_path)))
    if sys.platform != 'win32':
        raise NotImplementedError('daemon installation requires macOS or Windows')
    import xml.etree.ElementTree as ET
    root = ET.Element('Task', version='1.2', xmlns='http://schemas.microsoft.com/windows/2004/02/mit/task')
    triggers = ET.SubElement(root, 'Triggers')
    ET.SubElement(ET.SubElement(triggers, 'LogonTrigger'), 'Enabled').text = 'true'
    principals = ET.SubElement(root, 'Principals')
    principal = ET.SubElement(principals, 'Principal', id='Author')
    ET.SubElement(principal, 'LogonType').text = 'InteractiveToken'
    ET.SubElement(principal, 'RunLevel').text = 'LeastPrivilege'
    settings = ET.SubElement(root, 'Settings')
    for key, val in dict(MultipleInstancesPolicy='IgnoreNew', DisallowStartIfOnBatteries='false',
                         StopIfGoingOnBatteries='false', ExecutionTimeLimit='PT0S').items():
        ET.SubElement(settings, key).text = val
    restart = ET.SubElement(settings, 'RestartOnFailure')
    ET.SubElement(restart, 'Interval').text = 'PT1M'
    ET.SubElement(restart, 'Count').text = '999'
    action = ET.SubElement(ET.SubElement(root, 'Actions', Context='Author'), 'Exec')
    ET.SubElement(action, 'Command').text = str(argv[0])
    ET.SubElement(action, 'Arguments').text = subprocess.list2cmdline(list(map(str, argv[1:])))
    ET.SubElement(action, 'WorkingDirectory').text = str(cwd)
    return ET.tostring(root, encoding='utf-16', xml_declaration=True)


def service(label, action, *, argv=None, cwd=None, log_path=None):
    """Install/start/stop/remove the current user's daemon; propagate native failures."""
    if action not in ('install', 'start', 'stop', 'remove'):
        raise ValueError('unsupported service action')
    if not re.fullmatch(r'[A-Za-z0-9_.-]+', label):
        raise ValueError('invalid service label')
    if sys.platform == 'darwin':
        path = Path.home() / 'Library/LaunchAgents' / (label + '.plist')
        domain = f'gui/{os.getuid()}'
        if action == 'install':
            data = service_definition(label, argv, cwd, log_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as saved:
                saved.write(data)
            cmd = ['launchctl', 'bootstrap', domain, str(path)]
        else:
            if action in ('start', 'stop'):
                subprocess.run(['launchctl', 'enable' if action == 'start' else 'disable', domain + '/' + label],
                               check=True, capture_output=True, timeout=30)
            cmd = {'start': ['launchctl', 'kickstart', '-k', domain + '/' + label],
                   'stop': ['launchctl', 'kill', 'SIGTERM', domain + '/' + label],
                   'remove': ['launchctl', 'bootout', domain + '/' + label]}[action]
        subprocess.run(cmd, check=True, capture_output=True, timeout=30)
        if action == 'remove':
            path.unlink(missing_ok=True)
    elif sys.platform == 'win32':
        if action == 'install':
            data = service_definition(label, argv, cwd, log_path)
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / 'task.xml'
                path.write_bytes(data)
                subprocess.run(['schtasks', '/Create', '/TN', label, '/XML', str(path)], check=True, capture_output=True, timeout=30)
        else:
            cmd = {'start': ['/Run'], 'stop': ['/End'], 'remove': ['/Delete', '/F']}[action]
            subprocess.run(['schtasks', *cmd, '/TN', label], check=True, capture_output=True, timeout=30)
    else:
        raise NotImplementedError('daemon installation requires macOS or Windows')

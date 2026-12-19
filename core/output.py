"""저장할 파일 이름과 작업용 임시 파일."""
import ctypes
import os
import re
from ctypes import wintypes

_LEFTOVER = re.compile(r"~작업중_(\d+)(\(\d+\))?\.(xlsx|xlsm|hwpx|pdf)", re.IGNORECASE)
_QUERY_LIMITED_INFORMATION = 0x1000
_STILL_ACTIVE = 259
_ACCESS_DENIED = 5


def unique_path(folder, stem, extension):
    path = os.path.join(folder, stem + extension)
    number = 1
    while os.path.exists(path):
        number += 1
        path = os.path.join(folder, f"{stem}({number}){extension}")
    return path


def temporary_path(folder, extension):
    """저장 검사를 마치기 전까지 쓰는 이름. 프로세스 번호로 누구 것인지 알아봅니다."""
    return unique_path(folder, f"~작업중_{os.getpid()}", extension)


def _is_running(pid):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = kernel.OpenProcess(_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return ctypes.get_last_error() == _ACCESS_DENIED
    try:
        code = wintypes.DWORD()
        if not kernel.GetExitCodeProcess(handle, ctypes.byref(code)):
            return True     # 알 수 없으면 지우지 않습니다.
        return code.value == _STILL_ACTIVE
    finally:
        kernel.CloseHandle(handle)


def clean_leftovers(folder):
    """끝난 프로세스가 남긴 임시 파일을 지우고 지운 개수를 돌려줍니다."""
    try:
        names = os.listdir(folder)
    except OSError:
        return 0
    removed = 0
    for name in names:
        match = _LEFTOVER.fullmatch(name)
        if not match or int(match[1]) > 0xFFFFFFFF or _is_running(int(match[1])):
            continue
        try:
            os.remove(os.path.join(folder, name))
            removed += 1
        except OSError:
            pass
    return removed

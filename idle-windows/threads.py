#!/usr/bin/env python3
"""Which threads use CPU while a GPU window sits idle. Run after `cargo build --release --locked`; Windows only.

Groups each thread by the DLL its start address is in, so driver threads show up apart from the app's own.
"""
import collections, ctypes as c, os, subprocess, time
from ctypes import wintypes as w
import measure

K, N, P = c.WinDLL("kernel32"), c.WinDLL("ntdll"), c.WinDLL("psapi")
K.OpenThread.restype = K.CreateToolhelp32Snapshot.restype = w.HANDLE
SECONDS = 8


class Entry(c.Structure):
    _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("tid", w.DWORD), ("pid", w.DWORD), ("base", w.LONG), ("delta", w.LONG), ("flags", w.DWORD)]


class Module(c.Structure):
    _fields_ = [("base", c.c_void_p), ("size", w.DWORD), ("entry", c.c_void_p)]


def threads(pid):
    snap = w.HANDLE(K.CreateToolhelp32Snapshot(4, 0)); e = Entry(size=c.sizeof(Entry)); more = K.Thread32First(snap, c.byref(e))
    while more:
        if e.pid == pid: yield K.OpenThread(0x0040, False, e.tid)  # THREAD_QUERY_INFORMATION
        more = K.Thread32Next(snap, c.byref(e))
    K.CloseHandle(snap)


def modules(process):
    found, need = (c.c_void_p * 1024)(), w.DWORD(); P.EnumProcessModulesEx(process, found, c.sizeof(found), c.byref(need), 3)
    for m in found[: need.value // 8]:
        i, name = Module(), c.create_unicode_buffer(260)
        P.GetModuleInformation(process, c.c_void_p(m), c.byref(i), c.sizeof(i)); P.GetModuleBaseNameW(process, c.c_void_p(m), name, 260)
        yield i.base, i.base + i.size, name.value


def cycles(thread):
    n = c.c_uint64(); K.QueryThreadCycleTime(w.HANDLE(thread), c.byref(n)); return n.value


rate = measure.cycle_rate()
for app, extra in (("IRUI, GPU (wgpu)", {}), ("IRUI, GPU (wgpu)", {"VK_LOADER_DRIVERS_DISABLE": "*"}), ("Slint, GPU (FemtoVG, OpenGL)", {})):
    cmd, env = measure.APPS[app]
    p = subprocess.Popen([str(measure.HERE / cmd[0]), *cmd[1:]], env={**os.environ, **env, **extra}, stderr=subprocess.DEVNULL)
    try:
        measure.window(p.pid); time.sleep(4)
        before = {t: cycles(t) for t in threads(p.pid)}; time.sleep(SECONDS)
        spent = {t: (cycles(t) - n) / rate / SECONDS * 1000 for t, n in before.items()}
        mods, total = list(modules(w.HANDLE(int(p._handle)))), collections.Counter({cmd[0]: 0.0})
        for t, ms in spent.items():
            start = c.c_void_p(); N.NtQueryInformationThread(w.HANDLE(t), 9, c.byref(start), 8, None)
            total[next((n for a, b, n in mods if start.value and a <= start.value < b), "unknown")] += ms
        print(app, extra or "")
        for name, ms in total.most_common():
            if ms >= 0.01 or name == cmd[0]: print(f"  {name}: {ms:.2f} ms per second")
    finally:
        p.kill(); p.wait()

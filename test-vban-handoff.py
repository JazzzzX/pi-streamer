#!/usr/bin/env python3
"""Native Linux integration check for the built receiver; no DAC or emulator.
Run in the ARM64 builder as root, with /work/out/target read-only and a tmpfs
on /work/out/target/run. Simulate systemd passing the same UDP socket on stdin.
"""
import os
from pathlib import Path
import socket
import struct
import subprocess
import time

root = Path('/work/out/target')
out = root / 'run/test-vban.pcm'

def start():
    return subprocess.Popen(['chroot', str(root), '/usr/bin/vban_receptor', '-i', 'auto', '-p', '6980',
                             '-s', 'Stream1', '-b', 'file', '-d', '/run/test-vban.pcm'], stdin=rx,
                            stdout=subprocess.DEVNULL)

def send(sender, value, name=b'Stream1'):
    pcm = bytes([value]) * 1200  # 200 stereo frames, packed signed 24-bit
    header = struct.pack('<4sBBBB16sI', b'VBAN', 3, 199, 1, 2, name, value)
    sender.sendto(header + pcm, rx.getsockname())
    return pcm

def wait_for(proc, expected):
    try:
        assert proc.wait(timeout=4) == 0
        assert out.read_bytes() == expected, 'capture differs: wrong sender, stream or samples'
    finally:
        if proc.poll() is None:
            proc.kill(); proc.wait()

with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as rx, socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as a, socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as b:
    rx.setsockopt(socket.IPPROTO_IP, getattr(socket, 'IP_PKTINFO', 8), 1)  # systemd PassPacketInfo=yes on Linux
    rx.bind(('127.0.0.1', 0)); a.bind(('127.0.0.2', 0)); b.bind(('127.0.0.3', 0))
    p = start()
    send(b, 10, name=b'Other')  # wrong name cannot claim the receiver
    expected = send(a, 1)
    send(b, 20)                  # simultaneous sender cannot overwrite the owner
    expected += send(a, 2)
    # Non-owner traffic must not keep the first sender's lease alive.
    for _ in range(12):
        if p.poll() is not None: break
        send(b, 21); time.sleep(.2)
    wait_for(p, expected)
    # Empty any B datagrams queued during the service transition, just to make
    # the expected test capture deterministic. The actual socket keeps them.
    rx.setblocking(False)
    try:
        while True: rx.recv(2048)
    except BlockingIOError:
        pass
    rx.setblocking(True)
    p = start(); expected = send(b, 30); send(a, 3); expected += send(b, 31)
    wait_for(p, expected)
print('PASS: wrong stream ignored, one active sender, idle release, second IP takes over, PCM unchanged.')

"""Kernel Bypass and Real-Time Scheduling Intro.

Source: https://algo.monster/courses/quant/quant_kernel_bypass_realtime_scheduling_intro
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Your tick-to-trade is 20 us through the Linux network stack. How does kernel
bypass get it to 2 us, and what does SCHED_FIFO have to do with it?"

Model
-----
* The normal receive path: NIC DMA -> interrupt -> NAPI softirq -> IP/UDP
  stack -> socket buffer -> wake the blocked thread (a context switch) ->
  `recvfrom` syscall -> copy to user space. Each step costs, and the jitter
  comes from interrupts, softirqs and the scheduler (lesson 7.5).
* **Kernel bypass**: map the NIC's rings into user space and poll them from
  a pinned thread. No interrupts, syscalls, copies or wakeups.
    - **DPDK**: full user-space drivers. You get raw packets and must bring
      your own UDP/IP (or use a library).
    - **Solarflare/AMD OpenOnload** (socket API preserved via LD_PRELOAD) and
      **ef_vi** (raw, lowest latency); **Mellanox/NVIDIA VMA/XLIO**; **Exablaze /
      Cisco** low-latency NICs.
    - **AF_XDP / XDP**: in-kernel fast paths, a middle ground.
  Typical numbers: kernel UDP receive ~5-15 us, Onload ~1-2 us, ef_vi
  ~0.5-1 us, FPGA tick-to-trade in the tens to hundreds of ns.
* The price: a dedicated core spinning at 100%, specialized NICs and
  drivers, a user-space TCP for order entry (Onload does it), and harder
  debugging (tcpdump doesn't see bypassed traffic; you need NIC mirroring).
* **Real-time scheduling**: `SCHED_FIFO`/`SCHED_RR` (priority 1-99) preempt
  every normal (CFS/EEVDF) task. A busy-polling FIFO thread on a shared core
  starves kernel threads (RCU, ksoftirqd, kworkers) and can hang the box. The
  kernel's RT throttling (`sched_rt_runtime_us`, 95% default) is a safety
  net, not a design.
* The production recipe is usually **isolate rather than prioritize**:
  `isolcpus`/cpusets + `nohz_full` + `rcu_nocbs` + IRQ affinity, a normal
  SCHED_OTHER busy-poll thread pinned there (nothing competes with it),
  `mlockall`, huge pages, C-states and frequency fixed in BIOS (no deep
  sleep exit latency), and the hyper-thread sibling idle.

C++ -> Python
-------------
* Python isn't on a bypassed data path, but it **runs the control plane**:
  configuring cpusets, checking IRQ affinity, verifying `isolcpus` from
  `/proc/cmdline`, health checks, and analysing the latency captures. On
  Linux, `os.sched_setaffinity`, `os.sched_setscheduler(0, os.SCHED_FIFO,
  os.sched_param(50))` and `os.sched_get_priority_max` are all there.
* `latency_budget` below is an indicative tick-to-trade budget for the kernel
  path vs bypass. The numbers vary by hardware, so treat them as orders of
  magnitude to reason with.

Say it out loud
---------------
"Bypass maps the NIC rings into user space and a pinned thread polls them, so
there are no interrupts, syscalls, copies or wakeups, which takes receive from
~10 us to ~1 us with far less jitter. I isolate the core (isolcpus, nohz_full,
IRQs moved) instead of leaning on SCHED_FIFO, because a spinning RT thread on
a shared core starves the kernel."

Checkpoint
----------
Q: Why is a SCHED_FIFO busy-poll thread dangerous on a non-isolated core?
A: It never yields, so same-core kernel threads (RCU callbacks, softirqs,
   kworkers) starve. That leads to RCU stalls, network processing delays or a
   hung machine. Isolate the core or use SCHED_OTHER on an isolated core.
"""

from __future__ import annotations

import os

KERNEL_PATH_US = {
    "wire + NIC DMA": 0.5,
    "interrupt + NAPI softirq": 2.0,
    "IP/UDP stack": 1.5,
    "socket wakeup + context switch": 3.0,
    "recv syscall + copy": 1.5,
    "decode + strategy + encode": 1.0,
    "send syscall + TCP stack + NIC": 4.0,
}
BYPASS_PATH_US = {
    "wire + NIC DMA": 0.5,
    "poll user-space RX ring": 0.2,
    "decode + strategy + encode": 1.0,
    "user-space TCP send + doorbell": 0.5,
}


def latency_budget(path: dict[str, float]) -> float:
    return round(sum(path.values()), 3)


def scheduling_capabilities() -> dict[str, bool]:
    return {name: hasattr(os, name) for name in ("sched_setaffinity", "sched_setscheduler", "SCHED_FIFO")}


def isolated_cpus(cmdline: str) -> set[int]:
    """Parse isolcpus=2-5,8 from a kernel command line."""
    for tok in cmdline.split():
        if tok.startswith("isolcpus="):
            cpus: set[int] = set()
            for part in tok.split("=", 1)[1].split(","):
                if not part or not part[0].isdigit():
                    continue  # flags like "managed_irq" / "domain"
                if "-" in part:
                    lo, hi = part.split("-")
                    cpus.update(range(int(lo), int(hi) + 1))
                else:
                    cpus.add(int(part))
            return cpus
    return set()


def main() -> None:
    k, b = latency_budget(KERNEL_PATH_US), latency_budget(BYPASS_PATH_US)
    print(f"indicative tick-to-trade: kernel path {k} us vs bypass {b} us ({k / b:.0f}x)")
    for step, us in sorted(KERNEL_PATH_US.items(), key=lambda kv: -kv[1])[:3]:
        print(f"  biggest kernel costs: {step}: {us} us")
    print("scheduling syscalls available here:", scheduling_capabilities())
    try:
        with open("/proc/cmdline") as f:
            print("isolated CPUs on this host:", isolated_cpus(f.read()) or "none")
    except OSError:
        print("no /proc/cmdline (not Linux)")


def check() -> None:
    assert latency_budget(KERNEL_PATH_US) == 13.5 and latency_budget(BYPASS_PATH_US) == 2.2
    assert isolated_cpus("ro quiet isolcpus=managed_irq,domain,2-5,8 nohz_full=2-5") == {2, 3, 4, 5, 8}
    assert isolated_cpus("ro quiet") == set()


if __name__ == "__main__":
    main()

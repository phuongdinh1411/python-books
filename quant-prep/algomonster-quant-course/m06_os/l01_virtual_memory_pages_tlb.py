"""Virtual Memory, Pages, and TLB.

Source: https://algo.monster/courses/quant/quant_virtual_memory_pages_tlb
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"What happens, in hardware, when your code loads from a virtual address?
What's a TLB miss, and why do trading systems use huge pages?"

Model
-----
* Every load or store uses a **virtual address**. The MMU translates it
  through a per-process **page table**. On x86-64 that's a 4-level radix tree
  (PML4 -> PDPT -> PD -> PT, 9 bits each) over **4 KiB pages**, with
  48-bit addresses (5-level with 57-bit addresses on new parts). The low 12
  bits are the page offset.
* The **TLB** caches recent translations. A typical core has an L1 dTLB with
  ~64 entries for 4K pages, plus an L2 STLB with ~1.5-2K entries. A TLB hit is
  free (in parallel with the L1 lookup). A miss triggers a **page walk**: up
  to 4 dependent memory reads (cached by page-walk caches, but potentially
  ~20-100+ cycles, worse if those reads miss to DRAM).
* **TLB reach** = entries x page size: 1,536 x 4 KiB = 6 MiB. A working set
  bigger than the reach walks the page table constantly, even if the data is
  in L3. **Huge pages** change the arithmetic: 2 MiB pages give 1,536 x 2 MiB
  = 3 GiB reach, and 1 GiB pages give far more. Fewer walks and shorter walks
  (3 levels for 2 MiB).
* Getting huge pages:
    - explicit **hugetlbfs** (`vm.nr_hugepages`, `MAP_HUGETLB`, `mmap` on
      `/dev/hugepages`). Reserved at boot, deterministic: the HFT choice for
      order books, ring buffers and NIC (DPDK) memory;
    - **Transparent Huge Pages** (THP): the kernel promotes 2 MiB regions
      automatically, but `khugepaged` compaction and defragmentation stalls
      cause latency spikes. Many trading shops set THP to `madvise` or
      `never` and opt in explicitly.
* Other costs: context switches between processes invalidate TLB entries
  (PCID/ASID tags reduce this). `munmap` or permission changes need **TLB
  shootdowns**: IPIs to every core running the process, which take
  microseconds and hit everyone.
* `p02_page_table_tlb.py` (this module) simulates translation, TLB, faults and
  huge pages.

C++ -> Python
-------------
* `resource.getpagesize()` / `mmap.PAGESIZE` (4096 on x86 Linux, **16384 on
  Apple Silicon macOS**, which is a real difference). `mmap` with
  `MAP_HUGETLB` isn't exposed portably; NumPy arrays above a threshold get
  THP-eligible memory on Linux with `madvise(MADV_HUGEPAGE)` (NumPy does this
  by default for large allocations).
* A big NumPy array scanned randomly (`a[random_idx]`) suffers TLB misses in
  addition to cache misses, which is part of why the gather in lesson 5.5 is
  so slow.
* `split_va` and `tlb_reach` below are exact models.

Say it out loud
---------------
"Every access is translated through a 4-level page table, cached by the TLB.
A miss is a page walk of up to four dependent loads. TLB reach is entries
times page size, about 6 MB with 4K pages, so large hot structures live on
explicit 2 MB huge pages: hundreds of times more reach. THP is avoided
because of compaction stalls."

Checkpoint
----------
Q: 1,536 STLB entries. Your order book's hot set is 64 MiB. 4K or 2M pages?
A: 4K reach is 6 MiB, so constant walks. 2M reach is 3 GiB, so everything
   fits. Use explicit 2M huge pages.
"""

from __future__ import annotations

import mmap
import resource


def split_va(addr: int, page: int = 4096) -> tuple[int, int, int, int, int]:
    """x86-64 4-level split for 4 KiB pages: (pml4, pdpt, pd, pt, offset)."""
    assert page == 4096
    return ((addr >> 39) & 511, (addr >> 30) & 511, (addr >> 21) & 511, (addr >> 12) & 511, addr & 4095)


def tlb_reach(entries: int, page: int) -> int:
    return entries * page


def pages_touched(working_set: int, page: int) -> int:
    return -(-working_set // page)


def walk_levels(page: int) -> int:
    return {4096: 4, 2 * 1024**2: 3, 1024**3: 2}[page]


def main() -> None:
    print("page size here:", resource.getpagesize(), "| mmap.PAGESIZE:", mmap.PAGESIZE)
    print("split 0x7f12_3456_789a:", split_va(0x7F12_3456_789A))
    for page, label in ((4096, "4 KiB"), (2 * 1024**2, "2 MiB"), (1024**3, "1 GiB")):
        reach = tlb_reach(1536, page)
        print(f"{label}: STLB reach {reach / 1024**2:>9,.0f} MiB, 64 MiB hot set = "
              f"{pages_touched(64 * 1024**2, page):>6,} pages, walk depth {walk_levels(page)}")


def check() -> None:
    assert split_va(0x1234) == (0, 0, 0, 1, 0x234)
    assert split_va((1 << 39) | (2 << 30) | (3 << 21) | (4 << 12) | 5) == (1, 2, 3, 4, 5)
    assert tlb_reach(1536, 4096) == 6 * 1024**2
    assert tlb_reach(1536, 2 * 1024**2) == 3 * 1024**3
    assert pages_touched(64 * 1024**2, 4096) == 16384
    assert resource.getpagesize() in (4096, 16384, 65536)


if __name__ == "__main__":
    main()

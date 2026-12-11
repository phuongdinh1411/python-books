# AlgoMonster Quant SWE course, in Python

A complete Python companion to [AlgoMonster's Quant SWE Interview Prep course](https://algo.monster/courses/quant/quant_course_introduction). The course teaches the systems layer behind quant and HFT software-engineering interviews (memory layout, caches, allocation, dispatch, ownership, concurrency, the OS, networking, latency, trading systems, numerics and time) and explains everything in C++. This folder follows the course's structure, **10 modules, each with its lessons and its problem set**:

```
algomonster-quant-course/
├── m01_read_hot_code/        l01..l11 lessons, p01..p04 problems
├── m02_write_safe_cpp/       l01..l08,          p01..p05
├── m03_data_structures/      l01..l07,          p01..p06
├── m04_threads/              l01..l06,          p01..p05
├── m05_machine/              l01..l06,          p01..p04
├── m06_os/                   l01..l06,          p01..p04
├── m07_network/              l01..l06,          p01..p05
├── m08_debug_latency/        l01..l06,          p01..p04
├── m09_trading_systems/      l01..l06,          p01..p05
├── m10_numbers_time/         l01..l04,          p01..p06
├── test_lessons.py           every lesson's main() + check(), plus extra assertions on the free lessons
├── test_problems.py          every problem's site sample + extra cases
└── test_fuzz.py              brute-force oracles for 7 problems
```

`lNN` and `pNN` follow the course's own order within each module.

## Where the content comes from

| Content | Count | Source |
|---|---:|---|
| Lessons, free on the site | 11 | **Ported**: the lesson's model in my own words, with its C++ code translated to Python models and demos. |
| Lessons, paywalled | 55 | **Reconstructed from the lesson title only.** The site serves these pages empty, so each file is my own principal-engineer write-up of what that interview topic should cover. These are not AlgoMonster's text, and their numbers are indicative, so check them against your hardware and toolchain. Every one starts with `Status: RECONSTRUCTED`. |
| Problem sets | 48 | The course's end-of-module problems, which are the same set as [algo.monster/quant-practice](https://algo.monster/quant-practice). Each file links to its problem page and **restates the contract in condensed form in my own words** (input format, rules, output), enough to define `solve()`; the problem page is authoritative and holds the full statement. The solutions, approach notes and extra tests are original. They're renumbered in course order, and *FX Rates and Arbitrage* moved from Module 9 to Module 10, where the course puts it. |

## What each file contains

**Lesson files (`lNN_*.py`)** follow one template: **Interview prompt** → **Model** (the mechanism, with numbers) → **C++ shape** where it helps → **C++ → Python** (what changes, the Python equivalent, where it breaks) → **Say it out loud** (the answer to give) → **Checkpoint** (a quiz question with its answer). Then the code:

- exact small models of the mechanism, such as a vector growth model, a MESI line, a TSO store-buffer litmus test, an ABA replay on a Treiber stack, a seqlock with every interleaving, gshare vs bimodal, coordinated omission, the roofline model and an auction uncross;
- `check()`, which asserts the lesson's claims (run by `test_lessons.py`);
- `main()`, a runnable demo with timings next to the model.

**Problem files (`pNN_*.py`)** contain a docstring that restates the problem, a **C++ → Python** note and the approach with its complexity, plus `solve(stdin_text) -> stdout_text` in the site's I/O format, and `SAMPLE_IN`/`SAMPLE_OUT`/`EXTRA_CASES`. The site's in-browser Python uses function signatures such as `process_commands(commands)`, so adapt the parsing when you submit there. Problems marked **†** ask for a C++ class driven by a hidden harness. Python can't express those classes faithfully (it has no placement new, no moves, and no destructor ordering), so the file simulates the class and the driver together and prints the same lifecycle events.

```bash
uv run pytest quant-prep/algomonster-quant-course -q        # or `make test-prep` for every suite
uv run python quant-prep/algomonster-quant-course/m04_threads/l04_atomics_memory_order_intro.py
uv run python quant-prep/algomonster-quant-course/m09_trading_systems/p02_limit_order_book.py < input.txt
uv run python quant-prep/algomonster-quant-course/m01_read_hot_code/l11_module1_interview_drill.py --answers
```

Verification notes:

- Tests pass on CPython 3.12, 3.13 and 3.14. The timings in the demos come from an Apple M-series laptop and are illustrative only, and the tests never assert speed.
- A few checks are platform-aware: macOS reports 0 context switches in `getrusage`, its page size is 16 KiB, and `sched_setaffinity` is Linux-only.
- The site runs 8-19 hidden tests per problem that aren't public, so a pass here doesn't guarantee a pass there. Where a problem statement was ambiguous, the docstring says which reading was chosen.

## How to study it

1. For each module, read the lessons in order and run each one's `main()`. Answer its **Checkpoint** before you read the answer.
2. Write your own `solve` for each problem in a scratch file, run it against `SAMPLE_IN`/`EXTRA_CASES`, and then compare designs.
3. Rehearse **Say it out loud** with a 2-minute timer. `m01/l11` is a ready-made drill, and `m08/l06` checks the structure of your own debugging stories.

**For a Python / data-platform role**, prioritize lessons 1.1-1.5, 3.1-3.3, 4.1-4.3, 8.1-8.2, 9.1, 10.1-10.4, and the problem sets of Modules 3, 7, 8, 9 and 10 (data structures, feeds, latency stats, trading logic, exact numerics). Modules 2, 5 and 6 are mostly vocabulary and design discussion for that role.

## Python takeaways that contradict C++ intuition

All of these are demonstrated and asserted in the files:

1. **A Python `list` is `std::vector<T*>`**, the "vector of pointers" trap. Contiguous values need `array`/NumPy/Arrow (1.2, 1.3).
2. **`list.clear()` frees the buffer**, unlike `vector::clear()`. There's no `reserve`, and `np.append` in a loop is O(n²) (1.4, 3.2).
3. **`timeit` disables the GC**, hiding allocation-heavy code's GC passes. Lazy generators and `map` "benchmark" at zero cost (1.4, 1.9).
4. **`struct.calcsize("@Q8sqi")` is 28, not 32**: no tail padding (1.5).
5. **Python never copies implicitly**, so C++'s accidental-copy trap becomes accidental sharing (1.5).
6. **CPython 3.11+ specializes call sites** (PEP 659), so hoisting `append = out.append` barely matters any more. Batching into C does (1.6, 1.7).
7. **Local teardown order is unspecified in Python**: CPython 3.12-3.13 destroys a function's locals in declaration order (not LIFO), 3.14 in reverse. Use `with`/`ExitStack` when order matters (2.1, 2.2).
8. **Views pin, they don't dangle**: a 4-byte `memoryview` keeps a 10 MB buffer alive (2.4).
9. **Closures capture variables, not values**: late binding, and `del x` empties the cell (2.6).
10. **The GIL makes bytecodes atomic, not `counter += 1`**. Check-then-act still breaches a risk limit with every access locked (4.1).
11. **Since 3.12, the built-in `sum()` of floats is compensated** (Neumaier): `sum([1e16, 1, -1e16]) == 1.0` while a loop gives 0.0 (5.6).
12. **Refcount writes break copy-on-write after `fork()`**, so children copy the parent's heap just by reading it (6.2).
13. **`int(float("1.15") * 100) == 114`**: parse prices from strings into integer ticks (10.2).

## Course map

### Module 1: Read Hot Code

| # | Lesson | Python file | Source |
|---|---|---|---|
| 1 | [The Cost Model: What Big-O Hides](https://algo.monster/courses/quant/quant_cost_model_beyond_big_o) | [`l01_cost_model.py`](m01_read_hot_code/l01_cost_model.py) | free lesson, ported |
| 2 | [Memory Layout of Vectors and Linked Lists](https://algo.monster/courses/quant/quant_vector_vs_linked_list_performance) | [`l02_vector_vs_linked_list.py`](m01_read_hot_code/l02_vector_vs_linked_list.py) | free lesson, ported |
| 3 | [Cache Lines, Locality, and Pointer Chasing](https://algo.monster/courses/quant/quant_cache_lines_and_locality) | [`l03_cache_lines_and_locality.py`](m01_read_hot_code/l03_cache_lines_and_locality.py) | free lesson, ported |
| 4 | [Allocation in the Hot Path](https://algo.monster/courses/quant/quant_allocation_hot_path) | [`l04_allocation_hot_path.py`](m01_read_hot_code/l04_allocation_hot_path.py) | free lesson, ported |
| 5 | [Copies, Moves, and Object Layout](https://algo.monster/courses/quant/quant_copy_move_and_object_layout) | [`l05_copy_move_and_object_layout.py`](m01_read_hot_code/l05_copy_move_and_object_layout.py) | free lesson, ported |
| 6 | [Branches, Indirect Calls, and Inlining](https://algo.monster/courses/quant/quant_dispatch_and_branching_costs) | [`l06_branches_indirect_calls_inlining.py`](m01_read_hot_code/l06_branches_indirect_calls_inlining.py) | free lesson, ported |
| 7 | [Virtual Functions and Vtables](https://algo.monster/courses/quant/quant_virtual_functions_vtables) | [`l07_virtual_functions_vtables.py`](m01_read_hot_code/l07_virtual_functions_vtables.py) | free lesson, ported |
| 8 | [Type Erasure with std::function and std::any](https://algo.monster/courses/quant/quant_type_erasure_std_function_any) | [`l08_type_erasure_std_function_any.py`](m01_read_hot_code/l08_type_erasure_std_function_any.py) | paywalled, **reconstructed** |
| 9 | [Benchmarking Without Lying to Yourself](https://algo.monster/courses/quant/quant_benchmarking_without_lying) | [`l09_benchmarking_without_lying.py`](m01_read_hot_code/l09_benchmarking_without_lying.py) | paywalled, **reconstructed** |
| 10 | [Cost Model Checkpoint](https://algo.monster/courses/quant/quant_cost_model_checkpoint) | [`l10_cost_model_checkpoint.py`](m01_read_hot_code/l10_cost_model_checkpoint.py) | paywalled, **reconstructed** |
| 11 | [Module 1 Interview Drill: Reading Hot Code](https://algo.monster/courses/quant/quant_module1_interview_drill) | [`l11_module1_interview_drill.py`](m01_read_hot_code/l11_module1_interview_drill.py) | paywalled, **reconstructed** |

| # | Problem set | Python solution | Python angle |
|---|---|---|---|
| 1 | [Struct Layout and Padding](https://algo.monster/courses/quant/quant_ps_struct_layout) | [`p01_struct_layout.py`](m01_read_hot_code/p01_struct_layout.py) | `ctypes.Structure`, `struct.calcsize("@...")` |
| 2 | [Cache Lines Touched: AoS vs SoA](https://algo.monster/courses/quant/quant_ps_cache_lines_touched) | [`p02_cache_lines_touched.py`](m01_read_hot_code/p02_cache_lines_touched.py) | list of objects vs NumPy columns / structured dtype |
| 3 | [A Small Stack Machine](https://algo.monster/courses/quant/quant_ps_stack_machine) | [`p03_stack_machine.py`](m01_read_hot_code/p03_stack_machine.py) | decode once, then tight dispatch loop |
| 4 | [Small-Buffer Callable](https://algo.monster/courses/quant/quant_ps_small_buffer_callable) † | [`p04_small_buffer_callable.py`](m01_read_hot_code/p04_small_buffer_callable.py) | CPython freelists and pymalloc; models the driver |

### Module 2: Write Safe C++

| # | Lesson | Python file | Source |
|---|---|---|---|
| 1 | [Object Lifetime: When C++ Objects Begin and End](https://algo.monster/courses/quant/quant_cpp_lifetime_model) | [`l01_object_lifetime.py`](m02_write_safe_cpp/l01_object_lifetime.py) | free lesson, ported |
| 2 | [RAII: Cleanup That Happens Automatically](https://algo.monster/courses/quant/quant_raii_destructors_cleanup) | [`l02_raii_destructors_cleanup.py`](m02_write_safe_cpp/l02_raii_destructors_cleanup.py) | paywalled, **reconstructed** |
| 3 | [Raw Pointers, unique_ptr, shared_ptr, and weak_ptr](https://algo.monster/courses/quant/quant_pointer_ownership_models) | [`l03_pointer_ownership_models.py`](m02_write_safe_cpp/l03_pointer_ownership_models.py) | paywalled, **reconstructed** |
| 4 | [Dangling References, string_view, and span](https://algo.monster/courses/quant/quant_dangling_references_and_views) | [`l04_dangling_references_and_views.py`](m02_write_safe_cpp/l04_dangling_references_and_views.py) | paywalled, **reconstructed** |
| 5 | [Move Semantics Without Magic](https://algo.monster/courses/quant/quant_move_semantics_interview_depth) | [`l05_move_semantics_interview_depth.py`](m02_write_safe_cpp/l05_move_semantics_interview_depth.py) | paywalled, **reconstructed** |
| 6 | [Lambdas and Capture Lifetime](https://algo.monster/courses/quant/quant_lambdas_capture_lifetime) | [`l06_lambdas_capture_lifetime.py`](m02_write_safe_cpp/l06_lambdas_capture_lifetime.py) | paywalled, **reconstructed** |
| 7 | [Container Invalidation and Stable Handles](https://algo.monster/courses/quant/quant_container_invalidation_stable_handles) | [`l07_container_invalidation_stable_handles.py`](m02_write_safe_cpp/l07_container_invalidation_stable_handles.py) | paywalled, **reconstructed** |
| 8 | [C++ Casts and Type Safety](https://algo.monster/courses/quant/quant_casts_and_type_safety) | [`l08_casts_and_type_safety.py`](m02_write_safe_cpp/l08_casts_and_type_safety.py) | paywalled, **reconstructed** |

| # | Problem set | Python solution | Python angle |
|---|---|---|---|
| 1 | [UniquePtr with a Custom Deleter](https://algo.monster/courses/quant/quant_ps_unique_ptr) † | [`p01_unique_ptr.py`](m02_write_safe_cpp/p01_unique_ptr.py) | `with`, `ExitStack.pop_all()` as `release()` |
| 2 | [Rule-of-Five Buffer](https://algo.monster/courses/quant/quant_ps_rule_of_five_buffer) † | [`p02_rule_of_five_buffer.py`](m02_write_safe_cpp/p02_rule_of_five_buffer.py) | strong exception guarantee: build, then commit |
| 3 | [Generational Handle Pool](https://algo.monster/courses/quant/quant_ps_generational_handle_pool) | [`p03_generational_handle_pool.py`](m02_write_safe_cpp/p03_generational_handle_pool.py) | stable ids for shared memory / serialized refs |
| 4 | [Optional Without the Heap](https://algo.monster/courses/quant/quant_ps_optional) † | [`p04_optional.py`](m02_write_safe_cpp/p04_optional.py) | `None` is free; count constructions instead |
| 5 | [SharedPtr and WeakPtr](https://algo.monster/courses/quant/quant_ps_shared_ptr) † | [`p05_shared_ptr.py`](m02_write_safe_cpp/p05_shared_ptr.py) | CPython refcounts and `weakref.ref` as `lock()` |

### Module 3: Choose The Right Data Structure

| # | Lesson | Python file | Source |
|---|---|---|---|
| 1 | [STL Container Choice](https://algo.monster/courses/quant/quant_stl_container_choice) | [`l01_stl_container_choice.py`](m03_data_structures/l01_stl_container_choice.py) | free lesson, ported |
| 2 | [vector Size, Capacity, Growth, and reserve](https://algo.monster/courses/quant/quant_vector_capacity_growth) | [`l02_vector_capacity_growth.py`](m03_data_structures/l02_vector_capacity_growth.py) | paywalled, **reconstructed** |
| 3 | [unordered_map Buckets, Load Factor, and Rehashing](https://algo.monster/courses/quant/quant_unordered_map_buckets_rehashing) | [`l03_unordered_map_buckets_rehashing.py`](m03_data_structures/l03_unordered_map_buckets_rehashing.py) | paywalled, **reconstructed** |
| 4 | [map, list, and deque Trade-Offs](https://algo.monster/courses/quant/quant_map_list_deque_tradeoffs) | [`l04_map_list_deque_tradeoffs.py`](m03_data_structures/l04_map_list_deque_tradeoffs.py) | paywalled, **reconstructed** |
| 5 | [pmr, Allocators, and Object Pools](https://algo.monster/courses/quant/quant_pmr_allocators_pools) | [`l05_pmr_allocators_pools.py`](m03_data_structures/l05_pmr_allocators_pools.py) | paywalled, **reconstructed** |
| 6 | [Small Buffer Optimization](https://algo.monster/courses/quant/quant_small_buffer_optimization) | [`l06_small_buffer_optimization.py`](m03_data_structures/l06_small_buffer_optimization.py) | paywalled, **reconstructed** |
| 7 | [Templates, Forwarding, and std::variant](https://algo.monster/courses/quant/quant_templates_generic_programming) | [`l07_templates_generic_programming.py`](m03_data_structures/l07_templates_generic_programming.py) | paywalled, **reconstructed** |

| # | Problem set | Python solution | Python angle |
|---|---|---|---|
| 1 | [Chained Hash Map](https://algo.monster/courses/quant/quant_ps_chained_hash_map) | [`p01_chained_hash_map.py`](m03_data_structures/p01_chained_hash_map.py) | how load factor and rehashing work under `dict` |
| 2 | [Open-Addressing Map with Tombstones](https://algo.monster/courses/quant/quant_ps_open_addressing_map) | [`p02_open_addressing_map.py`](m03_data_structures/p02_open_addressing_map.py) | CPython `dict` probing and dummy (tombstone) slots |
| 3 | [TTL-Aware LRU Cache](https://algo.monster/courses/quant/quant_ps_ttl_lru_cache) | [`p03_ttl_lru_cache.py`](m03_data_structures/p03_ttl_lru_cache.py) | `OrderedDict` + expiry heap |
| 4 | [Tick-Indexed Price Ladder](https://algo.monster/courses/quant/quant_ps_price_ladder) | [`p04_price_ladder.py`](m03_data_structures/p04_price_ladder.py) | tick-indexed array (`array("q")` / NumPy) |
| 5 | [Vector Growth Tracker](https://algo.monster/courses/quant/quant_ps_vector_growth) † | [`p05_vector_growth.py`](m03_data_structures/p05_vector_growth.py) | `list` over-allocation (about 1.125x) vs 2x |
| 6 | [Fixed-Size Pool Allocator](https://algo.monster/courses/quant/quant_ps_pool_allocator) † | [`p06_pool_allocator.py`](m03_data_structures/p06_pool_allocator.py) | pymalloc pools and object reuse in hot loops |

### Module 4: Handle Threads Without Lying To Yourself

| # | Lesson | Python file | Source |
|---|---|---|---|
| 1 | [Threads, Shared State, and Data Races](https://algo.monster/courses/quant/quant_threads_shared_state_data_races) | [`l01_threads_data_races.py`](m04_threads/l01_threads_data_races.py) | free lesson, ported |
| 2 | [Mutexes, Lock Scope, and Contention](https://algo.monster/courses/quant/quant_mutexes_lock_scope_contention) | [`l02_mutexes_lock_scope_contention.py`](m04_threads/l02_mutexes_lock_scope_contention.py) | paywalled, **reconstructed** |
| 3 | [Condition Variables and Producer-Consumer Queues](https://algo.monster/courses/quant/quant_condition_variables_producer_consumer) | [`l03_condition_variables_producer_consumer.py`](m04_threads/l03_condition_variables_producer_consumer.py) | paywalled, **reconstructed** |
| 4 | [Atomics and Memory Ordering Intro](https://algo.monster/courses/quant/quant_atomics_memory_order_intro) | [`l04_atomics_memory_order_intro.py`](m04_threads/l04_atomics_memory_order_intro.py) | paywalled, **reconstructed** |
| 5 | [SPSC Ring Buffer Handoff](https://algo.monster/courses/quant/quant_spsc_ring_buffer_handoff) | [`l05_spsc_ring_buffer_handoff.py`](m04_threads/l05_spsc_ring_buffer_handoff.py) | paywalled, **reconstructed** |
| 6 | [Lock-Free Queue Concepts](https://algo.monster/courses/quant/quant_lock_free_queue_concepts) | [`l06_lock_free_queue_concepts.py`](m04_threads/l06_lock_free_queue_concepts.py) | paywalled, **reconstructed** |

| # | Problem set | Python solution | Python angle |
|---|---|---|---|
| 1 | [Data Race Detector](https://algo.monster/courses/quant/quant_ps_data_race_detector) | [`p01_data_race_detector.py`](m04_threads/p01_data_race_detector.py) | vector clocks (also distributed causality) |
| 2 | [Lock-Order Deadlock Detector](https://algo.monster/courses/quant/quant_ps_deadlock_detector) | [`p02_deadlock_detector.py`](m04_threads/p02_deadlock_detector.py) | lock-order graph, shortest-cycle BFS, Kahn |
| 3 | [Interleavings Under Sequential Consistency](https://algo.monster/courses/quant/quant_ps_sc_interleavings) | [`p03_sc_interleavings.py`](m04_threads/p03_sc_interleavings.py) | GIL, bytecode-level interleaving, lost update |
| 4 | [Bounded Queue Block/Wake Trace](https://algo.monster/courses/quant/quant_ps_bounded_queue_trace) | [`p04_bounded_queue_trace.py`](m04_threads/p04_bounded_queue_trace.py) | `threading.Condition` with a `while` loop |
| 5 | [Ring Buffer Backpressure](https://algo.monster/courses/quant/quant_ps_ring_buffer_backpressure) | [`p05_ring_buffer_backpressure.py`](m04_threads/p05_ring_buffer_backpressure.py) | `deque(maxlen)`, `queue.Queue(maxsize)` |

### Module 5: Understand The Machine

| # | Lesson | Python file | Source |
|---|---|---|---|
| 1 | [The CPU Cache Hierarchy](https://algo.monster/courses/quant/quant_cpu_cache_hierarchy) | [`l01_cpu_cache_hierarchy.py`](m05_machine/l01_cpu_cache_hierarchy.py) | free lesson, ported |
| 2 | [Cache Coherency and MESI](https://algo.monster/courses/quant/quant_cache_coherency_mesi) | [`l02_cache_coherency_mesi.py`](m05_machine/l02_cache_coherency_mesi.py) | paywalled, **reconstructed** |
| 3 | [False Sharing](https://algo.monster/courses/quant/quant_false_sharing_detection) | [`l03_false_sharing_detection.py`](m05_machine/l03_false_sharing_detection.py) | paywalled, **reconstructed** |
| 4 | [The CPU Pipeline and Branch Prediction](https://algo.monster/courses/quant/quant_cpu_pipeline_branch_prediction) | [`l04_cpu_pipeline_branch_prediction.py`](m05_machine/l04_cpu_pipeline_branch_prediction.py) | paywalled, **reconstructed** |
| 5 | [Prefetching and Streaming Access](https://algo.monster/courses/quant/quant_prefetching_and_streaming_access) | [`l05_prefetching_and_streaming_access.py`](m05_machine/l05_prefetching_and_streaming_access.py) | paywalled, **reconstructed** |
| 6 | [SIMD and Vectorization](https://algo.monster/courses/quant/quant_simd_vectorization_intro) | [`l06_simd_vectorization_intro.py`](m05_machine/l06_simd_vectorization_intro.py) | paywalled, **reconstructed** |

| # | Problem set | Python solution | Python angle |
|---|---|---|---|
| 1 | [Set-Associative Cache Simulator](https://algo.monster/courses/quant/quant_ps_cache_simulator) | [`p01_cache_simulator.py`](m05_machine/p01_cache_simulator.py) | `OrderedDict` per LRU set |
| 2 | [Branch Predictor Simulator](https://algo.monster/courses/quant/quant_ps_branch_predictor) | [`p02_branch_predictor.py`](m05_machine/p02_branch_predictor.py) | why sorted data / `np.where` is faster |
| 3 | [False Sharing Finder](https://algo.monster/courses/quant/quant_ps_false_sharing_finder) | [`p03_false_sharing_finder.py`](m05_machine/p03_false_sharing_finder.py) | per-worker counters in shared NumPy memory |
| 4 | [MESI Coherence Simulator](https://algo.monster/courses/quant/quant_ps_mesi_simulator) | [`p04_mesi_simulator.py`](m05_machine/p04_mesi_simulator.py) | why one shared counter never scales |

### Module 6: Understand The OS

| # | Lesson | Python file | Source |
|---|---|---|---|
| 1 | [Virtual Memory, Pages, and TLB](https://algo.monster/courses/quant/quant_virtual_memory_pages_tlb) | [`l01_virtual_memory_pages_tlb.py`](m06_os/l01_virtual_memory_pages_tlb.py) | paywalled, **reconstructed** |
| 2 | [Page Faults and Latency](https://algo.monster/courses/quant/quant_page_faults_latency) | [`l02_page_faults_latency.py`](m06_os/l02_page_faults_latency.py) | paywalled, **reconstructed** |
| 3 | [Context Switching and the Scheduler](https://algo.monster/courses/quant/quant_context_switching_scheduler) | [`l03_context_switching_scheduler.py`](m06_os/l03_context_switching_scheduler.py) | paywalled, **reconstructed** |
| 4 | [Processes, Threads, and IPC](https://algo.monster/courses/quant/quant_processes_threads_ipc) | [`l04_processes_threads_ipc.py`](m06_os/l04_processes_threads_ipc.py) | paywalled, **reconstructed** |
| 5 | [malloc Internals and the Hot Path](https://algo.monster/courses/quant/quant_malloc_internals_hot_path) | [`l05_malloc_internals_hot_path.py`](m06_os/l05_malloc_internals_hot_path.py) | paywalled, **reconstructed** |
| 6 | [Kernel Bypass and Real-Time Scheduling Intro](https://algo.monster/courses/quant/quant_kernel_bypass_realtime_scheduling_intro) | [`l06_kernel_bypass_realtime_scheduling_intro.py`](m06_os/l06_kernel_bypass_realtime_scheduling_intro.py) | paywalled, **reconstructed** |

| # | Problem set | Python solution | Python angle |
|---|---|---|---|
| 1 | [Coalescing Memory Allocator](https://algo.monster/courses/quant/quant_ps_coalescing_allocator) | [`p01_coalescing_allocator.py`](m06_os/p01_coalescing_allocator.py) | first fit + coalescing with `bisect` |
| 2 | [Page Table and TLB Simulator](https://algo.monster/courses/quant/quant_ps_page_table_tlb) | [`p02_page_table_tlb.py`](m06_os/p02_page_table_tlb.py) | first-touch faults of `np.zeros`, `mmap`, huge pages |
| 3 | [Scheduler Simulator](https://algo.monster/courses/quant/quant_ps_scheduler_simulator) | [`p03_scheduler_simulator.py`](m06_os/p03_scheduler_simulator.py) | GIL switch interval, `os.sched_setscheduler` |
| 4 | [Cheney's Copying Collector](https://algo.monster/courses/quant/quant_ps_cheney_collector) | [`p04_cheney_collector.py`](m06_os/p04_cheney_collector.py) | moving vs CPython's non-moving GC |

### Module 7: Understand The Network

| # | Lesson | Python file | Source |
|---|---|---|---|
| 1 | [Socket Programming Basics](https://algo.monster/courses/quant/quant_socket_programming_basics) | [`l01_socket_programming_basics.py`](m07_network/l01_socket_programming_basics.py) | paywalled, **reconstructed** |
| 2 | [TCP vs UDP Trade-Offs](https://algo.monster/courses/quant/quant_tcp_udp_tradeoffs) | [`l02_tcp_udp_tradeoffs.py`](m07_network/l02_tcp_udp_tradeoffs.py) | paywalled, **reconstructed** |
| 3 | [Market Data Feed Handler Shape](https://algo.monster/courses/quant/quant_market_data_feed_handler_shape) | [`l03_market_data_feed_handler_shape.py`](m07_network/l03_market_data_feed_handler_shape.py) | paywalled, **reconstructed** |
| 4 | [Packet Drops and Backpressure](https://algo.monster/courses/quant/quant_packet_drops_backpressure) | [`l04_packet_drops_backpressure.py`](m07_network/l04_packet_drops_backpressure.py) | paywalled, **reconstructed** |
| 5 | [Network Stack Latency](https://algo.monster/courses/quant/quant_network_stack_latency) | [`l05_network_stack_latency.py`](m07_network/l05_network_stack_latency.py) | paywalled, **reconstructed** |
| 6 | [RDMA and Specialized Networking Intro](https://algo.monster/courses/quant/quant_rdma_specialized_networking_intro) | [`l06_rdma_specialized_networking_intro.py`](m07_network/l06_rdma_specialized_networking_intro.py) | paywalled, **reconstructed** |

| # | Problem set | Python solution | Python angle |
|---|---|---|---|
| 1 | [TCP Stream Framing](https://algo.monster/courses/quant/quant_ps_tcp_stream_framing) | [`p01_tcp_stream_framing.py`](m07_network/p01_tcp_stream_framing.py) | `bytearray` + cursor, `struct.unpack_from` |
| 2 | [Binary Market Data Decoder](https://algo.monster/courses/quant/quant_ps_binary_market_data_decoder) | [`p02_binary_market_data_decoder.py`](m07_network/p02_binary_market_data_decoder.py) | `struct.Struct("<QBiI8s")`, no padding |
| 3 | [Conflating Queue](https://algo.monster/courses/quant/quant_ps_conflating_queue) | [`p03_conflating_queue.py`](m07_network/p03_conflating_queue.py) | an insertion-ordered `dict` *is* a conflating FIFO |
| 4 | [Deduplicated Stream Sums](https://algo.monster/courses/quant/quant_ps_deduplicated_stream_sums) | [`p04_deduplicated_stream_sums.py`](m07_network/p04_deduplicated_stream_sums.py) | `deque` + `set` dedup window |
| 5 | [Market Data Gap Recovery](https://algo.monster/courses/quant/quant_ps_market_data_gap_recovery) | [`p05_market_data_gap_recovery.py`](m07_network/p05_market_data_gap_recovery.py) | snapshot + sequenced deltas, lazy heaps |

### Module 8: Debug Latency

| # | Lesson | Python file | Source |
|---|---|---|---|
| 1 | [Latency Measurement and Percentiles](https://algo.monster/courses/quant/quant_latency_measurement_percentiles) | [`l01_latency_measurement_percentiles.py`](m08_debug_latency/l01_latency_measurement_percentiles.py) | paywalled, **reconstructed** |
| 2 | [Profiling the Hot Path](https://algo.monster/courses/quant/quant_profiling_hot_path_method) | [`l02_profiling_hot_path_method.py`](m08_debug_latency/l02_profiling_hot_path_method.py) | paywalled, **reconstructed** |
| 3 | [Performance Counters Intro](https://algo.monster/courses/quant/quant_perf_counters_intro) | [`l03_perf_counters_intro.py`](m08_debug_latency/l03_perf_counters_intro.py) | paywalled, **reconstructed** |
| 4 | [Memory Bottleneck Identification](https://algo.monster/courses/quant/quant_memory_bottleneck_identification) | [`l04_memory_bottleneck_identification.py`](m08_debug_latency/l04_memory_bottleneck_identification.py) | paywalled, **reconstructed** |
| 5 | [Lock Contention Debugging](https://algo.monster/courses/quant/quant_lock_contention_debugging) | [`l05_lock_contention_debugging.py`](m08_debug_latency/l05_lock_contention_debugging.py) | paywalled, **reconstructed** |
| 6 | [Systematic Debugging Storytelling](https://algo.monster/courses/quant/quant_systematic_debugging_storytelling) | [`l06_systematic_debugging_storytelling.py`](m08_debug_latency/l06_systematic_debugging_storytelling.py) | paywalled, **reconstructed** |

| # | Problem set | Python solution | Python angle |
|---|---|---|---|
| 1 | [Sliding Window Percentiles](https://algo.monster/courses/quant/quant_ps_sliding_window_percentiles) | [`p01_sliding_window_percentiles.py`](m08_debug_latency/p01_sliding_window_percentiles.py) | Fenwick tree over compressed values |
| 2 | [Log-Bucketed Latency Histogram](https://algo.monster/courses/quant/quant_ps_latency_histogram) | [`p02_latency_histogram.py`](m08_debug_latency/p02_latency_histogram.py) | `int.bit_length()`, mergeable HDR buckets |
| 3 | [Profile Aggregator](https://algo.monster/courses/quant/quant_ps_profile_aggregator) | [`p03_profile_aggregator.py`](m08_debug_latency/p03_profile_aggregator.py) | cProfile tottime/cumtime, folded stacks |
| 4 | [Lock Contention Report](https://algo.monster/courses/quant/quant_ps_lock_contention_report) | [`p04_lock_contention_report.py`](m08_debug_latency/p04_lock_contention_report.py) | timing `Lock.acquire` with `perf_counter_ns` |

### Module 9: Speak Trading Systems

| # | Lesson | Python file | Source |
|---|---|---|---|
| 1 | [Trade Lifecycle Overview](https://algo.monster/courses/quant/quant_trade_lifecycle_overview) | [`l01_trade_lifecycle_overview.py`](m09_trading_systems/l01_trade_lifecycle_overview.py) | paywalled, **reconstructed** |
| 2 | [Order Book API Shape](https://algo.monster/courses/quant/quant_order_book_api_shape) | [`l02_order_book_api_shape.py`](m09_trading_systems/l02_order_book_api_shape.py) | paywalled, **reconstructed** |
| 3 | [Matching Engine Concepts](https://algo.monster/courses/quant/quant_matching_engine_concepts) | [`l03_matching_engine_concepts.py`](m09_trading_systems/l03_matching_engine_concepts.py) | paywalled, **reconstructed** |
| 4 | [Order Gateway and Risk Checks](https://algo.monster/courses/quant/quant_order_gateway_risk_checks) | [`l04_order_gateway_risk_checks.py`](m09_trading_systems/l04_order_gateway_risk_checks.py) | paywalled, **reconstructed** |
| 5 | [Market Data to Strategy Handoff](https://algo.monster/courses/quant/quant_market_data_to_strategy_handoff) | [`l05_market_data_to_strategy_handoff.py`](m09_trading_systems/l05_market_data_to_strategy_handoff.py) | paywalled, **reconstructed** |
| 6 | [C++ HFT Pattern Map](https://algo.monster/courses/quant/quant_cpp_hft_pattern_map) | [`l06_cpp_hft_pattern_map.py`](m09_trading_systems/l06_cpp_hft_pattern_map.py) | paywalled, **reconstructed** |

| # | Problem set | Python solution | Python angle |
|---|---|---|---|
| 1 | [Order Lifecycle State Machine](https://algo.monster/courses/quant/quant_ps_order_lifecycle) | [`p01_order_lifecycle.py`](m09_trading_systems/p01_order_lifecycle.py) | transition table as a dict |
| 2 | [Limit Order Book](https://algo.monster/courses/quant/quant_ps_limit_order_book) | [`p02_limit_order_book.py`](m09_trading_systems/p02_limit_order_book.py) | dict + deque per level + heap of prices |
| 3 | [Pre-Trade Risk Gateway](https://algo.monster/courses/quant/quant_ps_pre_trade_risk_gateway) | [`p03_pre_trade_risk_gateway.py`](m09_trading_systems/p03_pre_trade_risk_gateway.py) | lazy integer token bucket |
| 4 | [Hierarchical Risk Limits](https://algo.monster/courses/quant/quant_ps_hierarchical_risk_limits) | [`p04_hierarchical_risk_limits.py`](m09_trading_systems/p04_hierarchical_risk_limits.py) | incremental roll-up along ancestors |
| 5 | [Market Data Toolkit](https://algo.monster/courses/quant/quant_ps_market_data_toolkit) | [`p05_market_data_toolkit.py`](m09_trading_systems/p05_market_data_toolkit.py) | exact int rounding, iterative preorder |

### Module 10: Handle Numbers And Time

| # | Lesson | Python file | Source |
|---|---|---|---|
| 1 | [Floating-Point Representation](https://algo.monster/courses/quant/quant_floating_point_representation) | [`l01_floating_point_representation.py`](m10_numbers_time/l01_floating_point_representation.py) | paywalled, **reconstructed** |
| 2 | [Integer Ticks and Price Representation](https://algo.monster/courses/quant/quant_integer_ticks_price_representation) | [`l02_integer_ticks_price_representation.py`](m10_numbers_time/l02_integer_ticks_price_representation.py) | paywalled, **reconstructed** |
| 3 | [Numerical Stability Intro](https://algo.monster/courses/quant/quant_numerical_stability_intro) | [`l03_numerical_stability_intro.py`](m10_numbers_time/l03_numerical_stability_intro.py) | paywalled, **reconstructed** |
| 4 | [Time, Timestamps, and Clocks](https://algo.monster/courses/quant/quant_time_timestamps_clocks) | [`l04_time_timestamps_clocks.py`](m10_numbers_time/l04_time_timestamps_clocks.py) | paywalled, **reconstructed** |

| # | Problem set | Python solution | Python angle |
|---|---|---|---|
| 1 | [Price Ticks Converter](https://algo.monster/courses/quant/quant_ps_price_ticks) | [`p01_price_ticks.py`](m10_numbers_time/p01_price_ticks.py) | scaled ints and floor `//`, no floats |
| 2 | [Large Number Arithmetic](https://algo.monster/courses/quant/quant_ps_large_number_arithmetic) | [`p02_large_number_arithmetic.py`](m10_numbers_time/p02_large_number_arithmetic.py) | digit / base-10^4 limb arithmetic |
| 3 | [Streaming Variance: Welford and Merge](https://algo.monster/courses/quant/quant_ps_streaming_variance) | [`p03_streaming_variance.py`](m10_numbers_time/p03_streaming_variance.py) | Welford + Chan merge vs `sum(x*x)` |
| 4 | [FX Rates and Arbitrage](https://algo.monster/courses/quant/quant_ps_fx_rates_and_arbitrage) | [`p04_fx_rates_and_arbitrage.py`](m10_numbers_time/p04_fx_rates_and_arbitrage.py) | max-product Floyd-Warshall, cached |
| 5 | [Timestamp Normalizer](https://algo.monster/courses/quant/quant_ps_timestamp_normalizer) | [`p05_timestamp_normalizer.py`](m10_numbers_time/p05_timestamp_normalizer.py) | `days_from_civil`; why pandas uses int64 ns |
| 6 | [Timer Scheduler](https://algo.monster/courses/quant/quant_ps_timer_scheduler) | [`p06_timer_scheduler.py`](m10_numbers_time/p06_timer_scheduler.py) | `heapq` + lazy cancel (asyncio's design) |

# Maximum Subarray Sum — Problem Variants

Every code block below is executed and checked against brute force by [`test_max_subarray_variants.py`](test_max_subarray_variants.py) (`uv run pytest guides`). §8–9 need `sortedcontainers` and are skipped without it.

---

## 1. Classic — Maximum Subarray Sum

> Find the contiguous subarray with the largest sum.

```python
def max_subarray(nums):
    best = cur = nums[0]
    for x in nums[1:]:
        cur  = max(x, cur + x)
        best = max(best, cur)
    return best
```

**Algorithm:** Kadane's — O(n) time, O(1) space

---

## 2. Circular — Maximum Subarray Sum in a Circular Array

> Array wraps around: subarray can span the end and the beginning.

```python
def min_subarray(nums):
    worst = cur = nums[0]
    for x in nums[1:]:
        cur   = min(x, cur + x)
        worst = min(worst, cur)
    return worst

def max_circular(nums):
    total    = sum(nums)
    max_norm = max_subarray(nums)              # normal Kadane
    if max_norm < 0:                           # all negative: the wrap would be empty
        return max_norm
    max_wrap = total - min_subarray(nums)      # removing the min middle = best wrap-around
    return max(max_norm, max_wrap)
```

**Key insight:** `max_wrap = total − min_subarray`

---

## 3. Maximum Subarray Product

> Maximise the product instead of the sum.

```python
def max_product(nums):
    best = cur_max = cur_min = nums[0]
    for x in nums[1:]:
        cur_max, cur_min = (
            max(x, cur_max * x, cur_min * x),
            min(x, cur_max * x, cur_min * x),
        )
        best = max(best, cur_max)
    return best
```

**Why track min:** a negative × negative = positive; min can flip to max.

---

## 4. Maximum Sum of Non-Adjacent Elements (House Robber)

> No two chosen elements can be adjacent.

```python
def max_non_adjacent(nums):
    prev2 = prev1 = 0
    for x in nums:
        prev2, prev1 = prev1, max(prev1, prev2 + x)
    return prev1
```

---

## 5. Maximum Subarray Sum with One Deletion Allowed

> You may delete at most one element to maximise the sum.

```python
def max_with_deletion(nums):
    # fwd[i] = max subarray sum ending at i
    # bwd[i] = max subarray sum starting at i
    n   = len(nums)
    fwd = [0] * n;  fwd[0] = nums[0]
    bwd = [0] * n;  bwd[-1] = nums[-1]

    for i in range(1, n):
        fwd[i] = max(nums[i], fwd[i-1] + nums[i])
    for i in range(n-2, -1, -1):
        bwd[i] = max(nums[i], bwd[i+1] + nums[i])

    best = max(fwd)                           # delete nothing
    for i in range(1, n-1):                  # delete element i
        best = max(best, fwd[i-1] + bwd[i+1])
    return best
```

---

## 6. Maximum Sum Subarray of Length Exactly K

> Fixed-size window.

```python
def max_sum_k(nums, k):
    window = sum(nums[:k])
    best   = window
    for i in range(k, len(nums)):
        window += nums[i] - nums[i - k]
        best    = max(best, window)
    return best
```

---

## 7. Maximum Average Subarray of Length At Least K

> Find the subarray with the highest average, length ≥ k.

**Approach:** binary search on the answer; subtract mid from every element,
then check if any subarray of length ≥ k has sum ≥ 0. O(n log n).

---

## 8. Maximum Subarray Sum ≤ K

> Largest sum that does not exceed K.

```python
from sortedcontainers import SortedList

def max_sum_no_more_than_k(nums, k):
    prefix = SortedList([0])
    best = float('-inf')
    cur  = 0
    for x in nums:
        cur += x
        # want largest prefix[j] s.t. cur - prefix[j] <= k → prefix[j] >= cur - k
        idx = prefix.bisect_left(cur - k)
        if idx < len(prefix):
            best = max(best, cur - prefix[idx])
        prefix.add(cur)
    return best
```

**O(n log n)** using a sorted prefix-sum structure.

---

## 9. Maximum Subarray Sum Modulo M

> Maximise `subarray_sum % m`.

```python
from sortedcontainers import SortedList

def max_sum_mod_m(nums, m):
    prefix = SortedList([0])
    best = cur = 0
    for x in nums:
        cur = (cur + x) % m
        # want the smallest earlier prefix[j] with prefix[j] > cur;
        # then (cur - prefix[j]) % m = cur - prefix[j] + m is as large as possible
        idx = prefix.bisect_right(cur)
        if idx < len(prefix):
            best = max(best, (cur - prefix[idx]) % m)
        best = max(best, cur)
        prefix.add(cur)
    return best
```

---

## 10. Maximum Sum Rectangle in a 2D Matrix

> Generalise to a matrix — find the submatrix with maximum sum.

```python
def max_sum_2d(matrix):
    rows, cols = len(matrix), len(matrix[0])
    best = float('-inf')
    for top in range(rows):
        col_sum = [0] * cols
        for bot in range(top, rows):
            for c in range(cols):
                col_sum[c] += matrix[bot][c]
            best = max(best, max_subarray(col_sum))   # Kadane on each column strip
    return best
```

**O(rows² × cols)** — fix top and bottom row, run Kadane on compressed columns.

---

## 11. Count Subarrays with Maximum Sum

> How many subarrays achieve the maximum sum?

```python
def count_max_subarrays(nums):
    # cur = best sum of a subarray ending here; cur_count = how many achieve it
    best = cur = nums[0]
    count = cur_count = 1
    for x in nums[1:]:
        if cur > 0:                # extending is strictly better: same count
            cur += x
        elif cur == 0:             # extending ties with restarting: both count
            cur = x;  cur_count += 1
        else:                      # restarting is strictly better
            cur = x;  cur_count = 1

        if cur > best:
            best = cur;  count = cur_count
        elif cur == best:
            count += cur_count
    return count
```

---

## Summary Table

| Variant | Key Technique | Time |
|---|---|---|
| Classic | Kadane's | O(n) |
| Circular | Total − min subarray | O(n) |
| Product | Track min and max | O(n) |
| Non-adjacent | DP (house robber) | O(n) |
| One deletion | Forward + backward Kadane | O(n) |
| Exactly k length | Sliding window | O(n) |
| Avg ≥ k length | Binary search + prefix sum | O(n log n) |
| Sum ≤ k | Sorted prefix sums | O(n log n) |
| Sum mod m | Sorted prefix sums | O(n log n) |
| 2D matrix | Kadane on column strips | O(r²c) |
| Count max | Kadane + count tracking | O(n) |

"""A Small Stack Machine.

Source: https://algo.monster/problems/quant_ps_stack_machine (C++ original)

Problem
-------
Interpret a program of N text instructions. Every stack value is a string.

    push value     push everything after the first space (bare "push" -> "")
    pop            discard the top
    printandpop    pop and print the top (an empty value prints an empty line)
    concat         a = pop(), b = pop(), push(b + a)
    <blank line>   no-op (empty or only spaces)
    jump index     pc = index                                  (Part 2)

Execution starts at pc = 0 and stops when pc moves past the last instruction.
Limits: N <= 200k, <= 2M executed instructions, <= 2M output characters.

C++ -> Python
-------------
The C++ lesson is about dispatch cost: a `switch` on an opcode beats virtual
calls, and decoding instructions once beats re-parsing every time. The same
holds in Python. Decode each line once into `(opcode_int, arg)`, then run a
tight loop with local variables. Repeated `concat` builds strings in O(len)
each time, but the output limit bounds that total.

Approach
--------
Pre-decode, then loop over `pc`. O(executed instructions + output size).
"""

from __future__ import annotations

import sys

NOP, PUSH, POP, PRINT, CONCAT, JUMP = range(6)


def _decode(line: str) -> tuple[int, object]:
    if not line.strip():
        return NOP, None
    op, _, rest = line.partition(" ")
    if op == "push":
        return PUSH, rest
    if op == "jump":
        return JUMP, int(rest)
    return {"pop": POP, "printandpop": PRINT, "concat": CONCAT}[op], None


def run_program(program: list[str]) -> list[str]:
    code = [_decode(line) for line in program]
    stack: list[str] = []
    out: list[str] = []
    push, pop = stack.append, stack.pop
    pc, n = 0, len(code)
    while pc < n:
        op, arg = code[pc]
        pc += 1
        if op == PUSH:
            push(arg)
        elif op == POP:
            pop()
        elif op == PRINT:
            out.append(pop())
        elif op == CONCAT:
            a = pop()
            push(pop() + a)
        elif op == JUMP:
            pc = arg
    return out


def solve(text: str) -> str:
    lines = text.split("\n")
    n = int(lines[0])
    program = [line.rstrip("\r") for line in lines[1 : 1 + n]]
    program += [""] * (n - len(program))  # a trailing blank line may be missing
    return "".join(v + "\n" for v in run_program(program))


SAMPLE_IN = """9
push build
push step 2
push skipped
pop

concat
push done
printandpop
printandpop
"""
SAMPLE_OUT = """done
buildstep 2
"""

# Own case (Part 2): jump over a block, then jump back into it.
EXTRA_CASES = [
    (
        "7\npush a\njump 4\npush skipped\njump 6\npush \nconcat\nprintandpop\n",
        "a\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))

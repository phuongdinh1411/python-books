# Chapter 13: Managing subprocesses

## Core idea
`asyncio.create_subprocess_exec` and `asyncio.create_subprocess_shell` start child processes and return a `Process` whose pipes are asyncio streams. The event loop keeps running other tasks while the child works. The chapter reads a child's output in full or line by line, runs many children concurrently under a limit, and talks to an interactive child through stdin.

## Why async subprocesses

`subprocess.run()` blocks the calling thread until the child exits, which in a coroutine freezes the event loop. The asyncio API waits for the child's output and exit without blocking.

## `create_subprocess_exec`

This form takes the program and its arguments as separate strings and runs no shell, so arguments cannot be misread as shell syntax.

```python
import asyncio

async def run_command():
    process = await asyncio.create_subprocess_exec(
        'ls', '-la',
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()   # reads both pipes and waits for exit
    print(stdout.decode())
    print(f'Return code: {process.returncode}')

asyncio.run(run_command())
```

| | `create_subprocess_exec` | `create_subprocess_shell` |
|---|---|---|
| Command | Program plus a list of arguments | One string, run by `/bin/sh` (or `cmd.exe`) |
| Injection risk with untrusted input | None from the shell | High; quote with `shlex.quote` |
| Use for | Most commands | Pipelines, globs, and other shell features |

```python
# fragment
process = await asyncio.create_subprocess_shell(
    'ls -la | grep ".py"',
    stdout=asyncio.subprocess.PIPE,
)
```

Without `PIPE`, the child inherits the parent's stdin, stdout, and stderr. `stderr=asyncio.subprocess.STDOUT` merges stderr into stdout, and `asyncio.subprocess.DEVNULL` discards a stream.

## Reading output

`communicate()` reads all of stdout and stderr into memory and waits for the child to exit. It suits small outputs.

For large or continuous output, read the stream line by line:

```python
async def stream_output():
    process = await asyncio.create_subprocess_exec(
        'python3', '-u', 'long_running_script.py',   # -u: unbuffered, so lines arrive as printed
        stdout=asyncio.subprocess.PIPE,
    )
    async for line in process.stdout:
        print(f'Output: {line.decode().rstrip()}')
    await process.wait()
    print(f'Finished with code {process.returncode}')
```

Do not call `process.wait()` while a pipe is still unread. The child blocks once the OS pipe buffer (often 64 KiB) fills, `wait()` waits for the child to exit, and both wait forever. The Python docs warn about this deadlock. Read the pipes to the end first, or use `communicate()`, which reads and waits together.

## Running subprocesses concurrently

```python
import asyncio

async def run_script(name: str, delay: int) -> str:
    process = await asyncio.create_subprocess_exec(
        'python3', '-c', f'import time; time.sleep({delay}); print("{name} done")',
        stdout=asyncio.subprocess.PIPE,
    )
    stdout, _ = await process.communicate()
    return stdout.decode().strip()

async def main():
    results = await asyncio.gather(
        run_script('A', 1),
        run_script('B', 2),
        run_script('C', 1),
    )
    print(results)            # ['A done', 'B done', 'C done'], after about 2 s, not 4

asyncio.run(main())
```

Each child is a real OS process, so a thousand concurrent `create_subprocess_exec` calls start a thousand processes. Cap them with a semaphore:

```python
# fragment
sem = asyncio.Semaphore(8)

async def run_limited(*cmd: str) -> bytes:
    async with sem:
        process = await asyncio.create_subprocess_exec(*cmd, stdout=asyncio.subprocess.PIPE)
        stdout, _ = await process.communicate()
        return stdout
```

## Writing to stdin

For a single input, pass it to `communicate()`:

```python
async def echo_through_child():
    process = await asyncio.create_subprocess_exec(
        'python3', '-c', 'print(input())',
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
    )
    stdout, _ = await process.communicate(input=b'Hello from parent\n')
    print(stdout.decode())    # Hello from parent
```

For an interactive child that asks several questions, write to `process.stdin` and read `process.stdout` in turns: `stdin.write(...)`, `await stdin.drain()`, then `await stdout.readline()`. Close stdin when you are done so the child sees end of file.

## Stopping a subprocess

```python
# fragment
process.terminate()                      # SIGTERM: ask it to exit
try:
    await asyncio.wait_for(process.wait(), timeout=5)
except TimeoutError:
    process.kill()                       # SIGKILL: force it
    await process.wait()                 # reap it, so no zombie is left
```

On Windows, `terminate()` and `kill()` are the same call (`TerminateProcess`).

## Timeouts

```python
# fragment
try:
    async with asyncio.timeout(10):
        stdout, _ = await process.communicate()
except TimeoutError:
    process.kill()
    await process.wait()
    raise
```

The timeout cancels the waiting coroutine, not the child. Kill the child yourself, or it keeps running after your code has given up.

## Takeaways
- Prefer `create_subprocess_exec` to the shell form, and never put untrusted input in a shell string.
- Use `communicate()` for small outputs and `async for line in process.stdout` for large or streaming ones. Never `wait()` while a pipe is unread.
- `gather` runs subprocesses concurrently. Cap the number with a semaphore.
- On timeout or shutdown, terminate the child, kill it if it does not exit, and always await `wait()`.

## Interview questions

1. Why can `await process.wait()` hang forever when the child was started with `stdout=PIPE`?
   <details><summary>Answer</summary>

   The child writes until the OS pipe buffer is full, then blocks waiting for someone to read. The parent waits for the child to exit and reads nothing. Neither side can make progress. Use `communicate()`, which reads the pipes while waiting, or read the stream to the end before calling `wait()`.

   </details>

2. When is `create_subprocess_shell` acceptable?
   <details><summary>Answer</summary>

   When the command is a fixed string you wrote, and you need shell features such as pipes, redirection, or globs. If any part comes from a user or external data, use `create_subprocess_exec` with an argument list, or at least `shlex.quote` each value, because the shell would interpret metacharacters in it.

   </details>

3. A task that runs `ffmpeg` is cancelled by a timeout. What happens to `ffmpeg`?
   <details><summary>Answer</summary>

   It keeps running. Cancellation stops the coroutine waiting on it, not the OS process. Catch the timeout or `CancelledError`, call `terminate()`, wait briefly, `kill()` if needed, and await `wait()` so the process is reaped. Re-raise the cancellation afterwards.

   </details>

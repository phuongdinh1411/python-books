"""Practice starter from README.md: a concurrency-limited URL fetcher.

Run with `uv run main.py`. Extensions to try (see README "Practice"):
retries with exponential back-off and jitter (Ch. 10), and a circuit
breaker that opens after 3 consecutive failures.
"""

import asyncio

import aiohttp

URLS = [f'https://httpbin.org/delay/{i % 3}' for i in range(12)]


async def fetch(session: aiohttp.ClientSession, sem: asyncio.Semaphore, url: str) -> tuple[str, int]:
    async with sem:                               # at most 3 requests at once
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as r:
                return (url, r.status)
        except (aiohttp.ClientError, TimeoutError):
            return (url, -1)


async def main() -> None:
    sem = asyncio.Semaphore(3)
    async with aiohttp.ClientSession() as session:
        tasks = [asyncio.create_task(fetch(session, sem, url)) for url in URLS]
        for next_done in asyncio.as_completed(tasks):
            url, status = await next_done
            print(f'{status}  {url}')


if __name__ == '__main__':
    asyncio.run(main())

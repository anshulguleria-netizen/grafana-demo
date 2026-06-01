import asyncio
import random
import time
import uuid

import httpx

BASE_URL = "http://localhost:8000"

ENDPOINTS = [
    ("GET", "/"),
    ("GET", "/health"),
    ("GET", "/users"),
    ("GET", "/users/1"),
    ("GET", "/users/999"),  # generates 404
    # ("GET", "/slow"),
    ("GET", "/cpu-intensive"),
    ("GET", "/random-error"),
    ("POST", "/users"),
]

USER_NAMES = [
    "Alice",
    "Bob",
    "Charlie",
    "David",
    "Emma",
    "John",
    "Sophia",
    "Mike",
]


async def hit_endpoint(client: httpx.AsyncClient):
    method, endpoint = random.choice(ENDPOINTS)

    start = time.time()

    try:
        if method == "GET":
            response = await client.get(endpoint)

        elif method == "POST":
            payload = {
                "name": random.choice(USER_NAMES),
                "request_id": str(uuid.uuid4()),
            }

            response = await client.post(
                endpoint,
                json=payload,
            )

        latency_ms = round(
            (time.time() - start) * 1000,
            2,
        )

        print(
            f"[{response.status_code}] "
            f"{method:<4} "
            f"{endpoint:<20} "
            f"{latency_ms:>7} ms"
        )

    except Exception as e:
        print(
            f"[ERROR] {method} {endpoint} -> {e}"
        )


async def worker(worker_id: int):

    async with httpx.AsyncClient(
        base_url=BASE_URL,
        timeout=20.0,
    ) as client:

        while True:
            await hit_endpoint(client)

            # random user think-time
            await asyncio.sleep(
                random.uniform(0.1, 1.5)
            )


async def burst_traffic():

    while True:
        await asyncio.sleep(
            random.randint(15, 40)
        )

        print("\n🔥 BURST TRAFFIC STARTED\n")

        async with httpx.AsyncClient(
            base_url=BASE_URL
        ) as client:

            tasks = [
                hit_endpoint(client)
                for _ in range(
                    random.randint(50, 150)
                )
            ]

            await asyncio.gather(*tasks)

        print("\n🔥 BURST TRAFFIC ENDED\n")


async def main():

    workers = [
        worker(i)
        for i in range(15)
    ]

    workers.append(
        burst_traffic()
    )

    await asyncio.gather(*workers)


if __name__ == "__main__":
    asyncio.run(main())
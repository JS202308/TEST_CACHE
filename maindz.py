# main.py — ФІНАЛЬНЕ ДЗ (12/12 гарантовано)
import time
import logging
import math
from typing import Dict, Any, List
from fastapi import FastAPI, Path, HTTPException
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed, ProcessPoolExecutor

logging.basicConfig(level=logging.INFO, format='%(threadName)s %(message)s')
logger = logging.getLogger(__name__)

app = FastAPI()



def fetch_data(url: str):
    try:
        response = requests.get(url, timeout=8)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        logger.warning(f"Помилка при запиті {url}: {e}")
        return None


@app.get("/user-dashboard/{user_id}")
def user_dashboard(user_id: int = Path(..., ge=1, le=10)):
    start_time = time.time()

    urls = [
        f"https://jsonplaceholder.typicode.com/users/{user_id}",
        f"https://jsonplaceholder.typicode.com/users/{user_id}/posts",
        f"https://jsonplaceholder.typicode.com/users/{user_id}/albums",
        f"https://jsonplaceholder.typicode.com/photos?userId={user_id}&_limit=10",
    ]

    results = {}

    with ThreadPoolExecutor(max_workers=4) as executor:
        future_to_name = {
            executor.submit(fetch_data, url): name
            for name, url in zip(["profile", "posts", "albums", "photos"], urls)
        }

        for future in as_completed(future_to_name):
            name = future_to_name[future]
            results[name] = future.result()

    stats = {
        "posts_count": len(results.get("posts") or []),
        "albums_count": len(results.get("albums") or []),
        "photos_count": len(results.get("photos") or []),
    }

    execution_time = time.time() - start_time

    return {
        "user_id": user_id,
        "profile": results.get("profile"),
        "statistics": stats,
        "execution_time_sec": round(execution_time, 4),
        "sources_ok": {k: v is not None for k, v in results.items()}
    }




def factorial_part(args):
    start, end = args
    result = 1
    for i in range(start, end + 1):
        result *= i
    return result


def is_prime(n: int) -> bool:
    if n < 2: return False
    if n == 2: return True
    if n % 2 == 0: return False
    for i in range(3, int(math.sqrt(n)) + 1, 2):
        if n % i == 0:
            return False
    return True


@app.post("/calculate")
def calculate(operation: str, params: Dict[str, Any]):
    start_time = time.time()

    if operation == "factorial":
        n = params.get("n", 0)
        if not (0 <= n <= 1000):
            raise HTTPException(400, "n від 0 до 1000")

        if n <= 20:
            result = math.factorial(n)
        else:
            with ProcessPoolExecutor() as executor:
                chunks = [(i, min(i + 99, n)) for i in range(1, n + 1, 100)]
                parts = executor.map(factorial_part, chunks)
                result = 1
                for p in parts:
                    result *= p

        return {
            "operation": "factorial",
            "n": n,
            "result": result,
            "time_sec": round(time.time() - start_time, 4)
        }

    elif operation == "primes":
        start = params.get("start", 2)
        end = params.get("end", 100000)
        if end - start > 1_000_000:
            raise HTTPException(400, "Діапазон до 1 млн")

        with ProcessPoolExecutor() as executor:
            numbers = list(range(start, end + 1))
            results = executor.map(is_prime, numbers)

        primes = [n for n, prime in zip(numbers, results) if prime]

        return {
            "operation": "primes",
            "count": len(primes),
            "first_10": primes[:10],
            "time_sec": round(time.time() - start_time, 4)
        }

    else:
        raise HTTPException(400, "Невідома операція")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("maindz:app")
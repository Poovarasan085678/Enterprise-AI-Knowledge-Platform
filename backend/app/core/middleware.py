import time
from fastapi import Request
from app.core.logger import logger


async def logging_middleware(request: Request, call_next):
    """
    Logs every request with method, path, status code and response time.
    This is what production APIs use to monitor traffic.
    """
    start_time = time.time()

    response = await call_next(request)

    process_time = (time.time() - start_time) * 1000
    logger.info(
        f"{request.method} {request.url.path} "
        f"→ {response.status_code} "
        f"[{process_time:.2f}ms]"
    )

    response.headers["X-Process-Time"] = f"{process_time:.2f}ms"
    return response
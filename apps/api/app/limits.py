"""Bound public JSON requests before parsing and isolate timed scientific work."""
from functools import wraps
from multiprocessing import get_context
from multiprocessing.connection import wait
from os import getenv
from threading import BoundedSemaphore

from fastapi import HTTPException
from starlette.responses import JSONResponse

_slot = BoundedSemaphore(1)
_BODY_LIMIT = 1024 * 1024


class BodyLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            return await self.app(scope, receive, send)
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > _BODY_LIMIT:
                response = JSONResponse({"detail": "Request exceeds 1 MiB"}, status_code=413)
                return await response(scope, receive, send)
            body.extend(chunk)
            if not message.get("more_body"):
                break

        async def replay():
            nonlocal body
            if body is None:
                return await receive()
            buffered, body = bytes(body), None
            return {"type": "http.request", "body": buffered, "more_body": False}

        await self.app(scope, replay, send)


def _run(name, inputs, channel):
    from . import main
    try:
        result = getattr(main, name).__wrapped__(inputs)
        channel.send((200, result))
    except HTTPException as exc:
        channel.send((exc.status_code, exc.detail))
    except Exception:
        channel.send((500, "Scientific calculation failed"))
    finally:
        channel.close()


def bounded_job(function):
    @wraps(function)
    def run(inputs):
        seconds = getenv("MAX_JOB_RUNTIME_SECONDS")
        if not seconds:
            return function(inputs)
        if not _slot.acquire(blocking=False):
            raise HTTPException(503, "A calculation is running. Try again shortly.")
        try:
            context = get_context("spawn")
            reader, writer = context.Pipe(duplex=False)
            with reader, writer:
                worker = context.Process(target=_run, args=(function.__name__, inputs, writer))
                worker.start()
                writer.close()
                try:
                    ready = wait([reader, worker.sentinel], timeout=int(seconds))
                    if not ready:
                        raise HTTPException(504, "Calculation exceeded its time limit")
                    try:
                        status, result = reader.recv()
                    except EOFError:
                        raise HTTPException(503, "Scientific worker stopped")
                    if status != 200:
                        raise HTTPException(status, result)
                    return result
                finally:
                    if worker.is_alive():
                        worker.kill()
                    worker.join()
                    worker.close()
        finally:
            _slot.release()
    return run

"""Spawn-safe static test worker with bounded cancellation and progress messages."""

import multiprocessing
import sys
import time

from geopy_lepro.application.projects.contracts import OperationCancelled


def static_worker(request, connection, stop):
    try:
        from geopy_lepro.engineering.piletest_py.static.processing import process

        connection.send(
            ("environment", {"qt_loaded": any(n.startswith("PySide6") for n in sys.modules)})
        )
        result = process(
            request, stop.is_set, lambda done, total: connection.send(("progress", done, total))
        )
        if not stop.is_set():
            connection.send(("result", result))
    except BaseException as error:
        connection.send(("error", type(error).__name__ + ": " + str(error)))
    finally:
        connection.close()


class SpawnStaticExecutor:
    def execute(self, request, cancelled, progress):
        context = multiprocessing.get_context("spawn")
        receiving, sending = context.Pipe(duplex=False)
        stop = context.Event()
        process = context.Process(
            target=static_worker, args=(request, sending, stop), name="GeoPy.lePRO static test"
        )
        started = time.monotonic()
        environment = {}
        try:
            if cancelled():
                raise OperationCancelled("Static processing cancelled before start")
            process.start()
            sending.close()
            while True:
                if cancelled():
                    raise OperationCancelled(
                        "Static processing cancelled; no partial interpretation committed"
                    )
                if time.monotonic() - started > 120:
                    raise RuntimeError("Static worker exceeded120seconds")
                if receiving.poll(0.05):
                    try:
                        message = receiving.recv()
                    except EOFError as error:
                        raise RuntimeError("Static worker disconnected") from error
                    if message[0] == "environment":
                        environment = message[1]
                    elif message[0] == "progress":
                        progress(message[1], message[2])
                    elif message[0] == "error":
                        raise RuntimeError("Static worker failed: " + message[1])
                    elif message[0] == "result":
                        return dict(message[1], worker=environment)
                    else:
                        raise RuntimeError("Unknown static worker response")
                elif not process.is_alive():
                    raise RuntimeError("Static worker exited without result")
        finally:
            stop.set()
            sending.close()
            receiving.close()
            if process.pid is not None:
                process.join(0.5)
                if process.is_alive():
                    process.terminate()
                    process.join(2)
                process.close()

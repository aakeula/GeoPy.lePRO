"""One bounded spawned process per structural job. Inputs/results are serializable data."""

import multiprocessing
import sys
import time
from collections.abc import Callable

from geopy_lepro.application.projects.contracts import OperationCancelled


def structural_worker(candidates, connection, stop):
    try:
        from geopy_lepro.engineering.foundationdesign_py.structural.sections import solve

        connection.send(
            ("environment", {"qt_loaded": any(name.startswith("PySide6") for name in sys.modules)})
        )
        for index, (label, request) in enumerate(candidates):
            if stop.is_set():
                return
            result = solve(request, stop.is_set)
            if stop.is_set():
                return
            connection.send(("case", index, label, result))
        connection.send(("done",))
    except BaseException as error:
        connection.send(("error", type(error).__name__ + ": " + str(error)))
    finally:
        connection.close()


class SpawnStructuralExecutor:
    def execute(
        self,
        candidates: list[tuple[str, dict]],
        cancelled: Callable[[], bool],
        progress: Callable[[int, int], None],
    ):
        if not 1 <= len(candidates) <= 5:
            raise ValueError("Structural job requires1-5 explicit candidates")
        context = multiprocessing.get_context("spawn")
        receiving, sending = context.Pipe(duplex=False)
        stop = context.Event()
        process = context.Process(
            target=structural_worker,
            args=(candidates, sending, stop),
            name="GeoPy.lePRO axial calculation",
        )
        results = []
        environment = {}
        started = time.monotonic()
        try:
            if cancelled():
                raise OperationCancelled("Structural cancelled before worker start")
            process.start()
            sending.close()
            progress(0, len(candidates))
            while True:
                if cancelled():
                    raise OperationCancelled(
                        "Structural cancelled; no partial resistance result committed"
                    )
                if time.monotonic() - started > 120:
                    raise RuntimeError("Structural worker timed out after120seconds")
                if receiving.poll(0.05):
                    try:
                        message = receiving.recv()
                    except EOFError as error:
                        raise RuntimeError(
                            "Structural worker disconnected before completion"
                        ) from error
                    if message[0] == "environment":
                        environment = message[1]
                    elif message[0] == "case":
                        if message[1] != len(results):
                            raise RuntimeError("Out-of-order worker result")
                        results.append({"candidate": message[2], "result": message[3]})
                        progress(len(results), len(candidates))
                    elif message[0] == "error":
                        raise RuntimeError("Structural worker failed: " + message[1])
                    elif message[0] == "done":
                        break
                    else:
                        raise RuntimeError("Unknown worker response")
                elif not process.is_alive():
                    raise RuntimeError(
                        f"Structural worker exited unexpectedly ({process.exitcode})"
                    )
            if cancelled():
                raise OperationCancelled("Structural cancelled before result handoff")
            if len(results) != len(candidates):
                raise RuntimeError("Incomplete worker batch; no partial result committed")
            return {"cases": results, "worker": environment}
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

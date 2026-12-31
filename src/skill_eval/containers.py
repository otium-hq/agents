"""Docker, and leaving nothing behind."""

import signal
import subprocess  # nosec B404: only docker, with fixed arguments
import sys


def docker(*args: str, stdin: bytes | None = None, seconds: int = 120) -> str:
    """Run docker, and stop at the first error."""
    done = subprocess.run(  # noqa: S603  # nosec B603 B607
        ["docker", *args],  # noqa: S607
        input=stdin,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT if args[0] == "logs" else subprocess.PIPE,
        timeout=seconds,
        check=False,
    )
    if done.returncode != 0:
        raise RuntimeError(f"docker {args[:5]}: {done.stderr.decode()[-1500:]}")
    return done.stdout.decode()


def wait_until_it_listens(name: str, port: int) -> None:
    """For a container with python. Without it the first request finds nobody."""
    look = f"""
import socket, time
for left in range(60, -1, -1):
    try:
        socket.create_connection(("127.0.0.1", {port})).close()
        break
    except OSError:
        if not left: raise
        time.sleep(0.5)
"""
    docker("exec", name, "python", "-c", look)


def clean_up_when_stopped() -> None:
    """A stopped run still deletes its containers."""

    def stop(*_: object) -> None:
        # Reason: the signal can come twice, from the shell and from uv, and the second would stop the clean-up
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        sys.exit(1)

    signal.signal(signal.SIGTERM, stop)

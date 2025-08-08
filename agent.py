from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
import subprocess
import os


# This agent exposes a single endpoint, `/run`, which executes arbitrary
# shell commands on the host.  Requests must include a `token` that
# matches the `SECRET` environment variable; otherwise a 403 error is
# returned.  Output is returned as JSON with exit code, stdout and
# stderr.  Commands have a hard‑coded timeout to prevent runaway
# processes.

app = FastAPI()

# Read the secret from the environment.  You must set this before
# launching the server (e.g. `export SECRET=your-long-secret`).  If it
# isn’t set, fall back to a placeholder; but in production you should
# always set an explicit secret.
SECRET = os.getenv("SECRET", "your-long-secret-here")


@app.get("/run")
async def run_command(cmd: str, token: str):
    """Execute a shell command after verifying the secret token.

    Parameters
    ----------
    cmd : str
        The shell command to run.  Must be URL encoded when sent via
        HTTP.  Commands are executed with `/bin/bash -lc` so pipes,
        redirects etc. are supported.
    token : str
        The secret token.  Must match `SECRET` or the request is
        rejected with 403.

    Returns
    -------
    JSONResponse
        A JSON object with keys `exit`, `stdout` and `stderr`.  If the
        command times out, exit code 124 is returned with `stderr`
        containing "timeout".
    """
    if token != SECRET:
        raise HTTPException(status_code=403, detail="Forbidden")

    try:
        # We use bash -lc to allow full shell syntax.  Limit runtime to
        # 60 seconds and capture output.  Increase the timeout if
        # necessary, but avoid unbounded runs.
        proc = subprocess.run(
            ["bash", "-lc", cmd],
            capture_output=True,
            text=True,
            timeout=60,
        )
        return JSONResponse({
            "exit": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
        })
    except subprocess.TimeoutExpired as e:
        return JSONResponse({
            "exit": 124,
            "stdout": e.stdout or "",
            "stderr": "timeout",
        })
"""
Start the installed program the way a user would and check it is still running after a few seconds.

  python ci/launch_check.py <launcher command> [seconds]
"""
import subprocess
import sys
import time

cmd = sys.argv[1]
wait = float(sys.argv[2]) if len(sys.argv) > 2 else 12
proc = subprocess.Popen([cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(wait)
if proc.poll() is None:
    proc.terminate()
    try:
        proc.wait(10)
    except subprocess.TimeoutExpired:
        proc.kill()
    print(f"PASS  {cmd} was still running after {wait:.0f}s")
    sys.exit(0)
print(f"FAIL  {cmd} exited with code {proc.returncode}:\n{proc.stdout.read()}")
sys.exit(1)

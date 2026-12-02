import subprocess
import sys
from sim.manifest import REPO_ROOT


def test_shared_browser_servo_profile_is_current():
    subprocess.run([sys.executable,str(REPO_ROOT/'tools/export_servo_profile.py'),'--check'],check=True,cwd=REPO_ROOT)

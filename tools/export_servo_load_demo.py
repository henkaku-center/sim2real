#!/usr/bin/env python3
"""Export real MuJoCo trajectories for the mobile servo-load replay."""
from pathlib import Path
import hashlib
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sim.servo_load import run_stand


def main():
    cases=[('Reference mass · nominal servo',0,1),
           ('+300 g · nominal servo',.3,1),
           ('+600 g · nominal servo',.6,1),
           ('Reference mass · 20% strength stress test',0,.2),
           ('+300 g · 20% strength stress test',.3,.2),
           ('+2 kg · nominal servo stress test',2,1)]
    output=[]
    for label,payload,strength in cases:
        result=run_stand(payload_kg=payload,strength=strength)
        result['label']=label
        output.append(result)
    root=Path(__file__).resolve().parents[1]
    sources=['manifest/robot.yaml','manifest/twin.yaml','manifest/servo-load.yaml',
             'models/internal-frame-s3.xml','assets/printing/internal-frame-s3/dynamics.json',
             'sim/servo_load.py','tools/export_servo_load_demo.py']
    hashes={name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in sources}
    path=root/'web/public/servo-load/cases.json'
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps({'version':1,'source_hashes':hashes,'cases':output},separators=(',',':'),allow_nan=False)+'\n')
    print(path)


if __name__=='__main__':
    main()

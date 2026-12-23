"""Independent policy evaluation and side-view kinematics for Walker2d-v5."""
import json, time, os, math
from pathlib import Path
import numpy as np
import gymnasium as gym
import mujoco

from gait_reward import feet,touches
TASK='Walker2d-v5'

def publish(path, data):
    tmp = path.with_name(path.name+'.part')
    tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')
    for i in range(30):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if i==29: raise
            time.sleep(.025)


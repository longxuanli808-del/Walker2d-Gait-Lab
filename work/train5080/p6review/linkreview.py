from pathlib import Path
import sys
DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(DIR.parent/'p6check'))
from link import *
head=head.replace("key='p6check'","key='p6review'")
assert "key='p6review'" in head
web=WEB.parent/'Phase6-Review'
web.mkdir(exist_ok=True)

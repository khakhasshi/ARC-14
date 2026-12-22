"""Selectable release and nominal interface data (millimetres, cold part)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REV = os.environ.get('ARC_EDITION','P0')
if REV not in ('P0','H1'):
    raise ValueError('Set ARC_EDITION to P0 or H1')
DIRECT = REV=='H1'
OUT = ROOT/('MOLD_TW_H1' if DIRECT else 'MOLD_TW')
WORK = Path(os.environ.get('ARC_WORK', ROOT/('.tw_h1_build' if DIRECT else '.tw_build')))
TOOL_NAME = 'ARC14_TW_'+REV
BODY_NAME = 'ARC14_H1' if DIRECT else 'ARC14_DFM'
DATE = '2026.12.17' if DIRECT else '2026.12.16'

# H1 uses a compliant, noncircular fit. WIDTH is the free span over the
# two contact lands, NOT the bore size of any third-party part.
WIDTH = 5.00
STEPS = (4.80,4.84,4.88,4.92,4.96,5.00)
MINOR = 4.64
ROOT_SPAN = 4.70
SLOT = 1.00
POST_H = 5.70
PAD_D = 6.60
LAND_LO,LAND_HI = 4.45,5.10
SEAT = 8.91  # in the local torso frame, Z=28.95 in the standing figure
TIP = 4.24
SOURCE = 'https://www.flickr.com/photos/61628236@N05/8354305365/'
ALT_SOURCE = 'https://www.youtube.com/watch?v=cCMqfoyWMUc'


def ejector_id(group,index):
    # M01 P00/P01 were the old head ejectors. Do not reuse these purchase IDs.
    number=index+(2 if DIRECT and group=='M01' else 0)
    return f'{group}P{number:02d}'

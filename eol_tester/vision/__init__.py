"""The camera checks, each in its own folder. Either camera can run each of them, with its
own taught parts:

  part_inspection/  the object check: the right part is in the fixture
  stripes/          the stripe check: the painted stripes on the cable
  optical/          the optical measurement: the cap (A) and the foam (B)

inspection.py runs the checks taught for a part on each cable, for the test engine. The rest
is shared: opening cameras (camera.py), evening out the light (enhance.py), the pictures kept
with each test (captures.py) and the settings (config.py).

Everything but config.py needs OpenCV, so import it only where a camera is in use.
"""

import os

# Media Foundation otherwise takes many seconds to open some USB cameras. OpenCV reads this
# when it is imported.
os.environ.setdefault("OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS", "0")

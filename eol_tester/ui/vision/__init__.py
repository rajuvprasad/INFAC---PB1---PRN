"""Vision Settings: setting up the cameras, and teaching and trying out their checks.

  page.py           the screen, with a tab for each check of each camera
  camera_dialog.py  choosing a camera and its picture settings
  object_check.py   teaching and testing the object check
  stripe_check.py   the same for the stripes
  optical_check.py  the same for the optical measurement, and its calibration
  roi_view.py       a picture on which boxes and points are drawn
  widgets.py        what the dialogs are built from
  style.py          colours, buttons and scrolling

The screens never judge anything themselves. They call the same checks as the test cycle, so
what is tried out here is what happens on the line. They need OpenCV.
"""

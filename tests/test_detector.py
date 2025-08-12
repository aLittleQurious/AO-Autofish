import os
import numpy as np
from fisher.detector import find_icon, fast_find_icon_multiscale
from unittest.mock import patch, MagicMock
import pytest

def test_find_icon_found():
    with patch("fisher.detector.pyautogui.locateOnScreen") as mock_locate, \
         patch("fisher.detector.pyautogui.center") as mock_center:

        mock_locate.return_value = (100, 100, 50, 50)
        mock_center.return_value = (125, 125)

        result = find_icon("fake_icon.png")
        assert result == (125, 125)
        mock_locate.assert_called_once()
        mock_center.assert_called_once()

def test_find_icon_not_found():
    with patch("fisher.detector.pyautogui.locateOnScreen", return_value=None):
        result = find_icon("nonexistent_icon.png")
        assert result is None

def test_fast_find_icon_multiscale_match():
    fake_image = np.zeros((100, 100, 3), dtype=np.uint8)

    with patch("fisher.detector.cv2.imread", return_value=fake_image), \
         patch("fisher.detector.ImageGrab.grab", return_value=fake_image), \
         patch("fisher.detector.cv2.cvtColor", return_value=fake_image), \
         patch("fisher.detector.cv2.resize", return_value=fake_image), \
         patch("fisher.detector.cv2.matchTemplate", return_value=np.array([[0.95]])), \
         patch("fisher.detector.cv2.minMaxLoc", return_value=(None, 0.95, None, (10, 20))):

        result = fast_find_icon_multiscale("test_icon.png", confidence=0.9)
        assert result == (10 + 100 // 2, 20 + 100 // 2)  # center of fake 100x100 image


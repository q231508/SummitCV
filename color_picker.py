import sys
import time
 
import cv2
import mss
import numpy as np
import pygetwindow as gw

import subprocess
import platform

import keyboard

from source_window import *
from computer_vision_window import *

class ColorPicker():
    def __init__(self, screenshot=None):
        self.height = 256
        self.width = 256
        self.hue = 0
        self.old_hue = -1
        self.tolerance = 1
        self.frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        self.bgr = None
        
        self.current_color = None
        self.current_color_lower = np.array([179, 255, 255], dtype=np.uint8)
        self.current_color_upper = np.array([0, 0, 0], dtype=np.uint8)
        self.clicked = False
        self.screenshot = screenshot
        self.screenshot_hsv = None
        self.mask = None
        self.mask_preview = None
        self.locked = False
        self.x = 0
        self.y = 0
        self.default_text = "Use Color? (Y/N)"
        (self.default_text_width, self.default_text_height), self.default_baseline = cv2.getTextSize(
            self.default_text,
            cv2.FONT_HERSHEY_SIMPLEX,
            .5,  # font scale
            2   # thickness
        )
        self.dragging = False
        self.selected = False
        self.lower = []
        self.upper = []
        self.tolerances = []
        self.done = False
    
    def initialize(self):
        cv2.namedWindow("SummitCV: Color Picker")
        cv2.setMouseCallback("SummitCV: Color Picker", self.on_mouse)
        cv2.createTrackbar("Tolerance", "SummitCV: Color Picker", 1, 100, self.tolerance_change) 
        cv2.createTrackbar("Hue", "SummitCV: Color Picker", 0, 179, self.on_change) 
        
        cv2.setMouseCallback("SummitCV", self.mouse_callback)
        if self.screenshot is not None:
            self.screenshot_hsv = cv2.cvtColor(self.screenshot, cv2.COLOR_BGR2HSV)
            
    def mouse_callback(self, event, x, y, flags, param):
        if not self.selected:
            if event == cv2.EVENT_LBUTTONDOWN:
                self.dragging = True
                pixel_color = self.screenshot[y, x]
                hsv_color = self.rgb_to_hsv(pixel_color[::-1])  # Convert BGR to RGB before converting to HSV
                self.hue = hsv_color[0]
                self.y = hsv_color[1]
                self.x = hsv_color[2]
                self.locked = True
                cv2.setTrackbarPos("Hue", "SummitCV: Color Picker", self.hue) 
                self.update_colors()
                self.update_mask()
                self.preview_mask()
            
            elif event == cv2.EVENT_MOUSEMOVE and self.dragging:
                pixel_color = self.screenshot[y, x]
                hsv_color = self.rgb_to_hsv(pixel_color[::-1])  # Convert BGR to RGB before converting to HSV
                self.hue = hsv_color[0]
                self.y = hsv_color[1]
                self.x = hsv_color[2]
                self.locked = True
                cv2.setTrackbarPos("Hue", "SummitCV: Color Picker", self.hue) 
                self.update_colors()
                self.update_mask()
                self.preview_mask()
            
            elif event == cv2.EVENT_LBUTTONUP:
                self.dragging = False
            
        
            
    def rgb_to_hsv(self, rgb):
        pixel = np.uint8([[rgb]])
        return cv2.cvtColor(pixel, cv2.COLOR_RGB2HSV)[0, 0]

    def on_mouse(self, event, x, y, flags, param):
        if not self.selected:

            if event == cv2.EVENT_MOUSEMOVE:

                if not self.locked:
                    self.y = y
                    self.x = x
                    self.update_mask()
                
                    
                if self.screenshot is not None:
                    self.preview_mask()
                    
            if event == cv2.EVENT_LBUTTONDOWN:
                self.locked = not self.locked 
                #self.clicked_color = np.array(self.frame[y][x], dtype=np.uint8)


    def update_mask(self):
        self.current_color = np.array(self.frame[self.y][self.x], dtype=np.uint8)
        
        for i in range(3):
            if i == 0:
                self.current_color_lower[i] = (int(self.current_color[i]) - self.tolerance) % 180

                self.current_color_upper[i] = (int(self.current_color[i]) + self.tolerance) % 180
                
            elif i > 0:
                self.current_color_lower[i] = max(int(self.current_color[i]) - self.tolerance, 0)
                self.current_color_upper[i] = min(int(self.current_color[i]) + self.tolerance, 255)

    
    def update_colors(self):
        if self.old_hue != self.hue:
            self.old_hue = self.hue
            for saturation in range(256):
                for value in range(256):
                    self.frame[saturation][value] = [self.hue, saturation, value]
                    
        self.bgr = cv2.cvtColor(self.frame, cv2.COLOR_HSV2BGR)
        
    def on_change(self, hue):
        if not self.selected:

            self.hue = hue
            self.update_mask()
    
    def tolerance_change(self, tolerance):
        if not self.selected:

            self.tolerance = tolerance
            self.update_mask()
            if self.screenshot is not None:
                self.preview_mask()

    def preview_mask(self):
        
        x, y = int(self.x), int(self.y)
        half = int(self.tolerance) // 2

        cv2.rectangle(
            self.bgr,
            (x - half, y - half),
            (x + half, y + half),
            (255, 255, 255),
            2
        )

        if self.screenshot_hsv is None or self.bgr is None or self.bgr.size == 0 :
            pass
        else:
        
            self.mask = cv2.inRange(self.screenshot_hsv, self.current_color_lower, self.current_color_upper)
            self.mask_preview = (self.screenshot).copy()  # white background
            self.mask_preview[self.mask > 0] = [255, 255, 255]
            cv2.imshow("SummitCV: Color Picker", self.bgr)
            cv2.imshow("SummitCV", self.mask_preview)
    
    def process_key(self, key):
        if key == ord("l") or key == ord("L") and not self.selected:
            self.locked = not self.locked
            
        if key == "enter":
            self.selected = True
            self.locked = True
            frame = self.bgr.copy()
            cv2.rectangle(frame, (10, 10), (245, 245), (240, 240, 240), cv2.FILLED)
            cv2.putText(frame, self.default_text, (138 - self.default_text_width, 128 - self.default_text_height), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 1)
            cv2.imshow("SummitCV: Color Picker", frame)
            while True:
                cv2.setTrackbarPos("Hue", "SummitCV: Color Picker", self.hue) 
                cv2.setTrackbarPos("Tolerance", "SummitCV: Color Picker", self.tolerance) 
   
                key = cv2.waitKey(1) & 0xFF
                
                if key == ord("n") or key == ord("N"):
                    self.selected = False
                    self.locked = False
                    break
                            
                elif key == ord('y') or key == ord('Y'):
                    self.confirmed = True
                    self.lower.append(self.current_color_lower)
                    self.upper.append(self.current_color_upper)
                    break
            
            if self.confirmed:
                frame = self.bgr.copy()
                cv2.rectangle(frame, (10, 10), (245, 245), (240, 240, 240), cv2.FILLED)
                cv2.putText(frame, "Pick more? (Y/N)", (138 - self.default_text_width, 128 - self.default_text_height), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 1)
                cv2.imshow("SummitCV: Color Picker", frame)
                while True:
                    cv2.setTrackbarPos("Hue", "SummitCV: Color Picker", self.hue) 
                    cv2.setTrackbarPos("Tolerance", "SummitCV: Color Picker", self.tolerance) 
    
                    key = cv2.waitKey(1) & 0xFF
                    
                    if key == ord("n") or key == ord("N"):
                        self.done = True
                        self.selected = False
                        self.locked = False
                        cv2.destroyWindow("SummitCV: Color Picker")
                        break
                                
                    elif key == ord('y') or key == ord('Y'):
                        self.confirmed = False
                        break
            

if __name__ == "__main__":
    color_picker = ColorPicker()
    color_picker.initialize()
    
    while True:
        color_picker.update_colors()
        cv2.imshow("SummitCV: Color Picker", color_picker.bgr)
        key = cv2.waitKey(1) & 0xFF
                    
        if key == ord("q") or key == 27 or keyboard.is_pressed("q") or keyboard.is_pressed("Q"):
            cv2.destroyWindow("SummitCV: Color Picker")
            break
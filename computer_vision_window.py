import sys
import time
 
import cv2
import mss
import numpy as np
import pygetwindow as gw

import subprocess
import platform

import keyboard

from color_picker import *
from source_window import *

class ComputerVisionWindow():
    def __init__(self, config=None):
        self.drawing = False
        self.display = None
        self.frame = None
        self.tracking_windows = {}
        self.current_tracking_window_id = 0
        self.hsv = None
        self.color_maps = [None, cv2.COLORMAP_INFERNO, cv2.COLORMAP_JET, cv2.COLORMAP_HOT, cv2.COLORMAP_COOL, cv2.COLORMAP_SPRING, cv2.COLORMAP_SUMMER, cv2.COLORMAP_AUTUMN, cv2.COLORMAP_WINTER]
        self.color_map_names = {None: "Grayscale", cv2.COLORMAP_INFERNO: "Inferno", cv2.COLORMAP_JET: "Jet", cv2.COLORMAP_HOT: "Hot", cv2.COLORMAP_COOL: "Cool", cv2.COLORMAP_SPRING: "Spring", cv2.COLORMAP_SUMMER: "Summer", cv2.COLORMAP_AUTUMN: "Autumn", cv2.COLORMAP_WINTER: "Winter"}
        self.current_color_map_id = 0
        self.display_modes = ["normal", "backprojection"]
        self.current_display_mode = 0 
        self.color_change = None
        self.config = config
        self.message = None
    
    def screenshot_to_bgr(self, screenshot):
        """
        Convert screenshot image to an OpenCV BGR image
        """
        
        frame = np.array(screenshot)
        frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
        self.frame = frame
        self.hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        return frame
    
    def check_for_calibrations(self):
        """
        Checks all tracking windows to see if any need to be calibrated.
        
        ONce calibrated, the tracking window is drawn onto the frame.
        """
        for window in self.tracking_windows.values():
            if not window.calibrated:                        
                self.display = frame
                self.calibrate_window(window)
                window.update_roi(frame)
                
            window.dest = cv2.calcBackProject(
                                    [self.hsv], 
                                    [0, 1], 
                                    window.roi_hist, 
                                    [0,180, 0, 256], 
                                    1
                                )
            window.draw_tracking_window()
            self.draw_tracking_window(frame, window)
        return
    
    def display_frame(self):
        if len(self.tracking_windows.values()) > 0:
            tracking_window = self.tracking_windows[self.current_tracking_window_id]
                
            if self.color_maps[self.current_color_map_id] is not None:
                                    tracking_window.dest = cv2.applyColorMap(tracking_window.dest, self.color_maps[self.current_color_map_id])                                            
        
            if self.display_modes[self.current_display_mode] == "backprojection":
                cv2.imshow("projection", tracking_window.dest)
            else:
                cv2.imshow("projection", self.frame)
        else:
            cv2.imshow("SummitCV", self.frame)
        
    def calibrate_window(self, tracking_window, color_change=None):

        original_id = self.current_tracking_window_id
        self.current_tracking_window_id = tracking_window.id
        self.color_change = color_change
        cv2.namedWindow("calibration")
        x, y, width, height = cv2.getWindowImageRect("calibration")

        cv2.setMouseCallback("calibration", self.mouse_callback)
        while not tracking_window.calibrated:
            cv2.imshow("calibration", self.display)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q") or key == 27:
                exit()
            
        cv2.destroyWindow("calibration")
        
        cv2.namedWindow("pick colors")
        if color_change:
            cv2.moveWindow("pick colors", x, y)
        else:
            cv2.moveWindow("pick colors", tracking_window.initial_x + x, tracking_window.initial_y + y)
        
        cv2.setMouseCallback("pick colors", self.pick_colors_callback)
        while not tracking_window.colors_picked:
            if color_change:
                cv2.imshow("pick colors", self.frame)
            else:
                cv2.imshow("pick colors", self.frame[tracking_window.initial_y:tracking_window.initial_y+tracking_window.initial_h, tracking_window.initial_x:tracking_window.initial_x+tracking_window.initial_w])
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q") or key == 27:
                exit()
                
        
        cv2.destroyWindow("pick colors")
        
        self.current_tracking_window_id = original_id
        tracking_window.colors_picked = True
        tracking_window.calibrated = True
        tracking_window.track_window = (tracking_window.initial_x, tracking_window.initial_y, tracking_window.initial_w, tracking_window.initial_h)
        tracking_window.camshift_track_window = (tracking_window.initial_x, tracking_window.initial_y, tracking_window.initial_w, tracking_window.initial_h)
        tracking_window.meanshift_track_window = (tracking_window.initial_x, tracking_window.initial_y, tracking_window.initial_w, tracking_window.initial_h)

    def mouse_callback(self, event, x, y, flags, param):
        tracking_window = self.tracking_windows[self.current_tracking_window_id]
        
        if event == cv2.EVENT_LBUTTONDOWN:
            self.drawing = True
            tracking_window.start_point = (x, y)
            tracking_window.current_point = (x, y)

        elif event == cv2.EVENT_MOUSEMOVE and self.drawing:
            tracking_window.current_point = (x, y)

            self.display = self.frame.copy()
            cv2.rectangle(
                self.display,
                tracking_window.start_point,
                tracking_window.current_point,
                (0, 255, 0),
                2
            )

        elif event == cv2.EVENT_LBUTTONUP:
            self.drawing = False
            tracking_window.current_point = (x, y)

            cv2.rectangle(
                self.display,
                tracking_window.start_point,
                tracking_window.current_point,
                (0, 255, 0),
                2
            )      
            
            tracking_window.calibrated = True
            
            if tracking_window.start_point[0] < tracking_window.current_point[0]:
                tracking_window.initial_x = tracking_window.start_point[0]
            else:
                tracking_window.initial_x = tracking_window.current_point[0]
            
            if tracking_window.start_point[1] < tracking_window.current_point[1]:
                tracking_window.initial_y = tracking_window.start_point[1]
            else:
                tracking_window.initial_y = tracking_window.current_point[1]
                
            if tracking_window.initial_x < 0:
                tracking_window.initial_x = 0
            elif tracking_window.initial_x >= self.frame.shape[1]:
                tracking_window.initial_x = self.frame.shape[1] - 1                
            if tracking_window.initial_y < 0:
                tracking_window.initial_y = 0
            elif tracking_window.initial_y >= self.frame.shape[0]:
                tracking_window.initial_y = self.frame.shape[0] - 1

            tracking_window.initial_w = abs(tracking_window.current_point[0] - tracking_window.start_point[0])
            tracking_window.initial_h = abs(tracking_window.current_point[1] - tracking_window.start_point[1])
            

    def pick_colors_callback(self, event, x, y, flags, param):
        tracking_window = self.tracking_windows[self.current_tracking_window_id]

        if event == cv2.EVENT_LBUTTONDOWN:
            # Get the pixel color at the clicked position
            if self.color_change:
                pixel_color = self.frame[y, x]
            else:
                pixel_color = self.frame[tracking_window.initial_y + y, tracking_window.initial_x + x]
            hsv_color = self.rgb_to_hsv(pixel_color[::-1])  # Convert BGR to RGB before converting to HSV
            print(f"Clicked color (BGR): {pixel_color}, (HSV): {hsv_color}")

            # Define a range around the clicked color
            lower_bound = np.array([
                max(0, int(hsv_color[0]) - 10),
                50,  # Minimum saturation to avoid very dull colors
                max(0, int(hsv_color[2]) - 10)
                ], dtype=np.uint8
            )
            upper_bound = np.array([
                min(179, int(hsv_color[0]) + 10), 
                min(255, int(hsv_color[1]) + 10), 
                min(255, int(hsv_color[2]) + 10)
                ], dtype=np.uint8
            )

            tracking_window.lower.append(lower_bound)
            tracking_window.upper.append(upper_bound)


        elif event == cv2.EVENT_LBUTTONUP:
            if len(tracking_window.lower) >= int(tracking_window.required_colors):  # Assuming we want to pick the specified number of colors
                tracking_window.colors_picked = True 
                self.color_change = None
                
    def rgb_to_hsv(self, rgb):
        pixel = np.uint8([[rgb]])
        return cv2.cvtColor(pixel, cv2.COLOR_RGB2HSV)[0, 0]
    
    def draw_tracking_window(self, frame, tracking_window):
        
        if not tracking_window.hide:
            if tracking_window.tracking_method[tracking_window.current_tracking_method_id] == "CamShift":
                x, y, w, h = tracking_window.camshift_track_window
                
                pts = cv2.boxPoints(tracking_window.track_box)
                pts = np.round(pts).astype(np.int32)
                if not tracking_window.selected:
                    cv2.polylines(
                        frame,
                        [pts],
                        True,
                        (0, 0, 255),  # Red
                        2
                    )
                    cv2.putText(
                        frame,
                        tracking_window.label,
                        (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (0, 0, 255),
                        2
                    )
                else:
                    cv2.polylines(
                        frame,
                        [pts],
                        True,
                        (0, 255, 0),  # Green
                        2
                    )
                    # Label the selected tracking window
                    cv2.putText(
                        frame,
                        tracking_window.label,
                        (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (0, 255, 0),
                        2
                    )
            else:
                x, y, w, h = tracking_window.meanshift_track_window
                
                if not tracking_window.selected:
                    cv2.rectangle(
                        frame,
                        (x, y),
                        (x + w, y + h),
                        (0, 0, 255),  # Red 
                        2
                    )
                    cv2.putText(
                        frame,
                        tracking_window.label,
                        (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (0, 0, 255),
                        2
                    )
                else:
                    cv2.rectangle(
                        frame,
                        (x, y),
                        (x + w, y + h),
                        (0, 255, 0),  # Green 
                        2
                    )
                    cv2.putText(
                        frame,
                        tracking_window.label,
                        (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (0, 255, 0),
                        2
                    )
                        
            # Draw the center point
            center_x = x + w // 2
            center_y = y + h // 2

            if not tracking_window.selected:
                cv2.circle(
                    frame,
                    (center_x, center_y),
                    4,
                    (0, 0, 255),  # Red
                    -1
                )
            else:
                cv2.circle(
                    frame,
                    (center_x, center_y),
                    4,
                    (0, 255, 0),  # Green
                    -1
                )
    
    def change_colormap(self):
        self.current_color_map_id = (self.current_color_map_id + 1) % len(self.color_maps)
        self.message = f"Switched to color map: {computer_vision_window.color_map_names[computer_vision_window.color_maps[computer_vision_window.current_color_map_id]]}"

    def create_tracking_window(self):
        color_picker = ColorPicker(self.frame)
        color_picker.initialize()
        while True:
            color_picker.update_colors()
            color_picker.preview_mask()

            key = cv2.waitKey(1) & 0xFF
                        
            if key != 255:
                if keyboard.is_pressed('enter'):
                    key = "enter"
                color_picker.process_key(key)
                
            if color_picker.done:
                break
        


if __name__ == "__main__":
    source = SourceWindow()
    computer_vision_window = ComputerVisionWindow()
    t = time.time()
    
    
    try:
        while True:
            if (time.time() - t) >= 1/60:
                t = time.time()
                
                screenshot = source.get_source_screenshot()
                frame = computer_vision_window.screenshot_to_bgr(screenshot)
                computer_vision_window.check_for_calibrations()
                computer_vision_window.display_frame()

                # q or Esc to quit
                key = cv2.waitKey(1) & 0xFF
                
                if key == ord("q") or key == 27 or keyboard.is_pressed("q") or keyboard.is_pressed("Q"):
                    break

                if key != 255:  
                    if key == ord("n") or key == ord("N"):
                        computer_vision_window.create_tracking_window()

    finally:
        cv2.destroyAllWindows()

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
from tracking_window import *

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
        self.next_available_id = 0
        self.head = None
        self.end = None
        self.old_x = None
        self.old_y = None
        self.typing = False
    
    def screenshot_to_bgr(self, screenshot):
        """
        Convert screenshot image to an OpenCV BGR image
        """
        
        frame = np.array(screenshot)
        frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
        self.frame = frame
        self.hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        return frame
    
    def check_for_calibrations(self, frame):
        """
        Checks all tracking windows to see if any need to be calibrated.
        
        ONce calibrated, the tracking window is drawn onto the frame.
        """
        for window in self.tracking_windows.values():
            if not window.calibrated:                        
                self.display = frame
                self.calibrate_window_size(window)
                window.update_roi(frame)
            else:
                cv2.setMouseCallback("SummitCV", self.mouse_callback)
                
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
    
    def display_frame(self, fps):
        if len(self.tracking_windows.values()) > 0:
            tracking_window = self.tracking_windows[self.current_tracking_window_id]
                
            if self.color_maps[self.current_color_map_id] is not None:
                                    tracking_window.dest = cv2.applyColorMap(tracking_window.dest, self.color_maps[self.current_color_map_id])                                            
        
            if self.display_modes[self.current_display_mode] == "backprojection":
                cv2.putText(tracking_window.dest, f"{fps} FPS", (0, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
                cv2.putText(tracking_window.dest, f"{fps} FPS", (0, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 1)

                cv2.imshow("SummitCV", tracking_window.dest)
            else:
                cv2.putText(self.frame, f"{fps} FPS", (0, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
                cv2.putText(self.frame, f"{fps} FPS", (0, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 1)
                cv2.imshow("SummitCV", self.frame)
        else:
            cv2.putText(self.frame, f"{fps} FPS", (0, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
            cv2.putText(self.frame, f"{fps} FPS", (0, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 1)
            cv2.imshow("SummitCV", self.frame)
        
        
    def calibrate_window_size(self, tracking_window, color_change=None):

        original_id = self.current_tracking_window_id
        self.current_tracking_window_id = tracking_window.id
        self.color_change = color_change
        self.display = self.frame.copy()


        cv2.setMouseCallback("SummitCV", self.mouse_callback)
        while not tracking_window.calibrated:
            cv2.imshow("SummitCV", self.display)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q") or key == 27:
                exit()
            
        
        self.current_tracking_window_id = original_id
        tracking_window.colors_picked = True
        tracking_window.calibrated = True
        tracking_window.track_window = (tracking_window.initial_x, tracking_window.initial_y, tracking_window.initial_w, tracking_window.initial_h)
        tracking_window.camshift_track_window = (tracking_window.initial_x, tracking_window.initial_y, tracking_window.initial_w, tracking_window.initial_h)
        tracking_window.meanshift_track_window = (tracking_window.initial_x, tracking_window.initial_y, tracking_window.initial_w, tracking_window.initial_h)

    def mouse_callback(self, event, x, y, flags, param):
        tracking_window = self.tracking_windows[self.current_tracking_window_id]
        if not tracking_window.calibrated:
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

        elif tracking_window.calibrated and tracking_window.selected:
            if event == cv2.EVENT_LBUTTONDOWN:
                tracking_window.change_label = False
                self.typing = False
                
            if x in range(tracking_window.x, tracking_window.x + tracking_window.w+1) and y in range(tracking_window.y, tracking_window.y + tracking_window.h+1):
                tracking_window.hovering = True
                if event == cv2.EVENT_LBUTTONDOWN:
                    tracking_window.dragging = True
                    self.x_offset = x - tracking_window.x
                    self.y_offset = y - tracking_window.y
                
                elif event == cv2.EVENT_MOUSEMOVE and tracking_window.dragging:
                    new_x = x - self.x_offset
                    new_y = y - self.y_offset


                    if new_x < 0:
                        new_x = 0
                    if new_x + tracking_window.w > self.frame.shape[1]:
                        new_x = self.frame.shape[1] - tracking_window.w
                    
                    if new_y < 0:
                        new_y = 0
                    if new_y + tracking_window.h > self.frame.shape[0]:
                        new_y = self.frame.shape[0] - tracking_window.h
                    
                    
                    
                    if tracking_window.tracking_method[tracking_window.current_tracking_method_id] == "MeanShift":
                        tracking_window.meanshift_track_window = (new_x, new_y, tracking_window.w, tracking_window.h)

                    elif tracking_window.tracking_method[tracking_window.current_tracking_method_id] == "CamShift":
                        tracking_window.camshift_track_window = (new_x, new_y, tracking_window.w, tracking_window.h)
                
                elif event == cv2.EVENT_LBUTTONDBLCLK:
                    tracking_window.change_label = True
                    self.typing = True
                    
                elif event == cv2.EVENT_LBUTTONUP:
                    tracking_window.dragging = False
            else:
                tracking_window.dragging = False
                tracking_window.hovering = False
    
    def draw_tracking_window(self, frame, tracking_window):
        if not tracking_window.selected:
            tracking_window.color = (0, 0, 255)
        else:
            if tracking_window.hovering:
                tracking_window.color = (0, 255, 255)
            else:
                tracking_window.color = (0, 255, 0)
                
        if not tracking_window.hide:
                    
            if tracking_window.tracking_method[tracking_window.current_tracking_method_id] == "CamShift":
                
                pts = cv2.boxPoints(tracking_window.track_box)
                pts = np.round(pts).astype(np.int32)

                cv2.polylines(
                    frame,
                    [pts],
                    True,
                    tracking_window.color,
                    2
                )
                
            elif tracking_window.tracking_method[tracking_window.current_tracking_method_id] == "MeanShift":
                
                cv2.rectangle(
                    frame,
                    (tracking_window.x, tracking_window.y),
                    (tracking_window.x + tracking_window.w, tracking_window.y + tracking_window.h),
                    tracking_window.color,
                    2
                )
                        
            # Draw the center point

            cv2.circle(
                frame,
                (tracking_window.center_x, tracking_window.center_y),
                4,
                tracking_window.color,
                -1
            )
            
            if tracking_window.change_label:
                text_color = (255, 255, 255)
                (label_width, label_height), _ = cv2.getTextSize(
                                    tracking_window.label,
                                    cv2.FONT_HERSHEY_SIMPLEX,
                                    0.6,
                                    2
                                )
                cv2.rectangle(
                    frame,
                    (tracking_window.x, tracking_window.y - 10 - label_height),
                    (tracking_window.x + label_width, tracking_window.y - 10),
                    (255, 0, 0),
                    cv2.FILLED
                )  
            else:
                text_color = tracking_window.color
                
            cv2.putText(
                frame,
                tracking_window.label,
                (tracking_window.x, tracking_window.y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                text_color,
                2
            )
            
            cv2.putText(
                frame,
                f"Center: {tracking_window.center_x}x, {tracking_window.center_y}y",
                (tracking_window.x, tracking_window.y + tracking_window.h + 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                tracking_window.color,
                2
            )  

    
    def create_tracking_window(self):
        color_picker = ColorPicker(self.frame)
        self.create_mask(color_picker)
        if color_picker.picked_colors and color_picker.done:
            
            tracking_window = self.create_window(color_picker)
            self.calibrate_window_size(tracking_window)
            tracking_window.update_roi(self.frame)
            tracking_window.dest = cv2.calcBackProject(
                        [self.hsv], 
                        [0, 1], 
                        tracking_window.roi_hist, 
                        [0,180, 0, 256], 
                        1
                    )
            tracking_window.draw_tracking_window()
        else:
            pass
    
    def create_mask(self, color_picker):
        color_picker.initialize()
        while True:
            color_picker.update_colors()
            color_picker.preview_mask()

            key = cv2.waitKey(1) & 0xFF
                        
            if key != 255:
                if keyboard.is_pressed('enter'):
                    key = "enter"
                color_picker.process_key(key)
                    
                if (color_picker.picked_colors and color_picker.done) or color_picker.quit:
                    break
    
    def create_window(self, color_picker):
        previous_window = self.get_last_window()
        
        tracking_window = TrackingWindow(self.next_available_id, color_picker.lower, color_picker.upper, color_picker.colors)
        tracking_window.colors_picked = True
        self.tracking_windows[self.next_available_id] = tracking_window
        
        if previous_window is not None:
            previous_window.next = tracking_window
            tracking_window.prev = previous_window
        else:
            self.head = tracking_window
            tracking_window.prev = tracking_window
            tracking_window.selected = True
            self.current_tracking_window_id = tracking_window.id 

        
        tracking_window.next = self.head
        self.head.prev = tracking_window
        self.end = tracking_window    
           
        self.next_available_id+=1

        return tracking_window
        

    def get_last_window(self):
        if len(self.tracking_windows) > 0:
            last_id = next(reversed(self.tracking_windows))
            last_window = self.tracking_windows[last_id]
            return last_window
        else:
            return None
    
    def get_tracking_window_by_id(self, id):
        tracking_window = self.tracking_windows[id]
        return

    
    def get_current_tracking_window(self):
        tracking_window = self.tracking_windows[self.current_tracking_window_id]
        return tracking_window
        
    def select_left_tracking_window(self):
        if len(self.tracking_windows) > 1:
            tracking_window = self.get_current_tracking_window()
            tracking_window.selected = False
            
            if tracking_window.prev:
                tracking_window.prev.selected = True
                tracking_window = tracking_window.prev
                message = f"Selected window: {tracking_window.label}"
            else:
                self.end.selected = True
                tracking_window = self.end
                message = f"Selected window: {tracking_window.label}"
                
            self.current_tracking_window_id = tracking_window.id

    def select_right_tracking_window(self):        
        if len(self.tracking_windows) > 1:
            tracking_window = self.get_current_tracking_window()
            tracking_window.selected = False
            
            if tracking_window.next:
                tracking_window.next.selected = True
                tracking_window = tracking_window.next
                message = f"Selected window: {tracking_window.label}"
            else:
                self.head.selected = True
                tracking_window = self.head
                message = f"Selected window: {tracking_window.label}"
            self.current_tracking_window_id = tracking_window.id

    def delete_tracking_window(self):
        if len(self.tracking_windows) > 0:

            removed_window = self.get_current_tracking_window()
            removed_window.prev.next = removed_window.next
            removed_window.next.prev = removed_window.prev
            
            if self.head == removed_window:
                self.current_tracking_window_id = removed_window.next.id
                removed_window.next.selected = True
            
            else:
                self.current_tracking_window_id = removed_window.prev.id
                removed_window.prev.selected = True
            
                                                    
            self.tracking_windows.pop(removed_window.id, None)
            message = f"Removed tracking window: {removed_window.label}"
    
    def hide_tracking_window(self):
        tracking_window = self.get_current_tracking_window()
        tracking_window.hide = not tracking_window.hide
        if tracking_window.hide:
            message = "Tracking window hidden"
        else:
            message = "Tracking window shown"
    
    def change_current_window_tracking_method(self):
        tracking_window = self.get_current_tracking_window()
        tracking_window.new_tracking_method = True
        tracking_window.current_tracking_method_id = (tracking_window.current_tracking_method_id + 1) % len(tracking_window.tracking_method)

    def change_display_mode(self):
        self.current_display_mode = (self.current_display_mode + 1) % len(self.display_modes)

    def change_colormap(self):
        self.current_color_map_id = (self.current_color_map_id + 1) % len(self.color_maps)
        self.message = f"Switched to color map: {self.color_map_names[self.color_maps[self.current_color_map_id]]}"
    
    def change_label(self, key):
        tracking_window = self.get_current_tracking_window()

        
        
        if key != 255:
            if key == 8:
                if len(tracking_window.label) > 0:
                    tracking_window.label = tracking_window.label[:-1]
                
            elif key == 13:
                self.typing = False
                tracking_window.change_label = False
                
                
            else:
                tracking_window.label += chr(key)

        
if __name__ == "__main__":
    source = SourceWindow()
    computer_vision_window = ComputerVisionWindow()
    t = time.time()
    
    
    try:
        while True:
            diff = time.time() - t
            if (diff) >= 1/60:
                fps = (60//diff) // 100
                t = time.time()
                
                
                screenshot = source.get_source_screenshot()
                frame = computer_vision_window.screenshot_to_bgr(screenshot)
                computer_vision_window.check_for_calibrations()
                computer_vision_window.display_frame(fps)

                # q or Esc to quit
                key = cv2.waitKey(1) & 0xFF
                
                if gw.getActiveWindow().title == "SummitCV":
                    if not computer_vision_window.typing:
                        if key == ord("q") or key == 27 or keyboard.is_pressed("q") or keyboard.is_pressed("Q"):
                            break

                        if key != 255:  
                            if key == ord("n") or key == ord("N"):
                                computer_vision_window.create_tracking_window()
                                
                            elif keyboard.is_pressed("left"):
                                computer_vision_window.select_left_tracking_window()

                            elif keyboard.is_pressed("right"):
                                computer_vision_window.select_right_tracking_window()
                            
                            elif  key == ord("x") or key == ord("X"):
                                computer_vision_window.delete_tracking_window()
                            
                            elif key == ord("c") or key == ord("C"):
                                computer_vision_window.change_colormap()
                                
                            elif key == ord("d") or key == ord("D"):
                                computer_vision_window.change_display_mode()
                                
                            elif key == ord("t") or key == ord("T"):
                                computer_vision_window.change_current_window_tracking_method()
                                
                            elif key == ord("h") or key == ord("H"):
                                computer_vision_window.hide_tracking_window()
                            
                            elif key == ord("s") or key == ord("S"):
                                source = SourceWindow()
                    else:
                        computer_vision_window.change_label(key)

    finally:
        cv2.destroyAllWindows()

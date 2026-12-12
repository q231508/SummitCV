import cv2
import numpy as np
import keyboard

from .source_window import *
from .computer_vision_window import *

class ColorPicker():
    """
    This is the color wheel's class.
    
    This class is used when creating a new window, and when changing masks.
    """
    def __init__(self, screenshot=None):
        self.height = 256
        self.width = 256
        self.hue = 0
        self.old_hue = -1
        self.sat_val_tolerance = 1
        self.hue_tolerance = 1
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
        self.sat_val_tolerances = []
        self.picked_colors = False
        self.done = False
        self.colors = 0
        self.quit = False
        
    
    def initialize(self):
        """
        Initializes the window, setting up the mouse callback and sliders
        """
        cv2.namedWindow("SummitCV: Color Picker")
        cv2.setMouseCallback("SummitCV: Color Picker", self.on_mouse)
        cv2.createTrackbar("S/V Range", "SummitCV: Color Picker", 1, 255, self.sat_val_tolerance_change) 
        cv2.createTrackbar("Hue Range", "SummitCV: Color Picker", 1, 179, self.hue_tolerance_change) 
        cv2.createTrackbar("Hue", "SummitCV: Color Picker", 0, 179, self.on_change) 
        
        cv2.setMouseCallback("SummitCV", self.mouse_callback)
        if self.screenshot is not None:
            self.screenshot_hsv = cv2.cvtColor(self.screenshot, cv2.COLOR_BGR2HSV)
            
    def mouse_callback(self, event, x, y, flags, param):
        """
        The color wheel's 1st callback function. This is applied to the SummitCV screenshot.
        
        This function allows the user to sample colors from the screenshot, which are then reflected in the color wheel.
        
        The user can click or click+drag across the screenshot to choose the desired color.
        
        After sampling, the color wheel is locked to let the user decide if they want to keep the color or not.
        
        """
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
        """
        Converts an rgb pixel color to hsv
        """
        pixel = np.uint8([[rgb]])
        return cv2.cvtColor(pixel, cv2.COLOR_RGB2HSV)[0, 0]

    def on_mouse(self, event, x, y, flags, param):
        """
        The color wheel's second callback function. This is applied to the picker itself.
        
        This function allows the user to select the color they want from the window.
        
        By clicking on the colored area, the user can lock in the current color.
        
        While locked, moving the mouse will not change the current color.
        
        When unlocked, the user can move the mouse to select new colors.
        """
        if not self.selected:
            if x < 0:
                self.x = 0
            elif x > 255:
                self.x = 255
                
            if y < 0:
                self.y = 0
            elif y > 255:
                self.y = 255
            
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
        """
        Updates the current color's upper/lower thresholds in accordance to the chosen tolerance values.
        """
        self.current_color = np.array(self.frame[self.y][self.x], dtype=np.uint8)
        
        for i in range(3):
            if i == 0:
                self.current_color_lower[i] = max(int(self.current_color[i]) - self.hue_tolerance, 0)

                self.current_color_upper[i] = min(int(self.current_color[i]) + self.hue_tolerance, 179) 
                
            elif i > 0:
                self.current_color_lower[i] = max(int(self.current_color[i]) - self.sat_val_tolerance, 0)
                self.current_color_upper[i] = min(int(self.current_color[i]) + self.sat_val_tolerance, 255)

    
    def update_colors(self):
        """
        Updates the color wheel's displayed colors when changing hues.
        """
        if self.old_hue != self.hue:
            self.old_hue = self.hue
            for saturation in range(256):
                for value in range(256):
                    self.frame[saturation][value] = [self.hue, saturation, value]
                    
        self.bgr = cv2.cvtColor(self.frame, cv2.COLOR_HSV2BGR)
        
    def on_change(self, hue):
        """
        Executes when the hue slider value is shifted.
        """
        if not self.selected:

            self.hue = hue
            self.update_mask()
    
    def sat_val_tolerance_change(self, sat_val_tolerance):
        """
        Executes when the S/V tolerance slider value is shifted.
        """
        if not self.selected:

            self.sat_val_tolerance = sat_val_tolerance
            self.update_mask()
            if self.screenshot is not None:
                self.preview_mask()

    def hue_tolerance_change(self, hue_tolerance):
        """
        Executes when the H tolerance slider value is shifted.
        """
        if not self.selected:

            self.hue_tolerance = hue_tolerance
            self.update_mask()
            if self.screenshot is not None:
                self.preview_mask()

    def preview_mask(self):
        """
        Previews what the current mask would look like on the screenshot.
        
        Colors that match the mask are whited out.
        
        Colors that do not match the mask are left unchanged.
        """
        x, y = int(self.x), int(self.y)
        half = int(self.sat_val_tolerance) // 2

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
        """
        Processes keys entered to control the color picker
        """
        if key == ord("l") or key == ord("L") and not self.selected:
            self.locked = not self.locked
        
        elif key == ord("q") or key == ord("Q"):
            self.done = True
            self.selected = False
            self.locked = False
            cv2.destroyWindow("SummitCV: Color Picker")
            self.quit = True
            
        elif key == "enter":
            self.selected = True
            self.locked = True
            frame = self.bgr.copy()
            cv2.rectangle(frame, (0, 0), (255, 255), (240, 240, 240), cv2.FILLED)
            cv2.putText(frame, self.default_text, (138 - self.default_text_width, 128 - self.default_text_height), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 1)
            cv2.imshow("SummitCV: Color Picker", frame)
            while True:
                cv2.setTrackbarPos("Hue", "SummitCV: Color Picker", self.hue) 
                cv2.setTrackbarPos("S/V Range", "SummitCV: Color Picker", self.sat_val_tolerance) 
                cv2.setTrackbarPos("Hue Range", "SummitCV: Color Picker", self.hue_tolerance) 

                key = cv2.waitKey(1) & 0xFF
                
                if key == ord("n") or key == ord("N"):
                    self.selected = False
                    self.locked = False
                    self.confirmed = False
                    break
                            
                elif key == ord('y') or key == ord('Y'):
                    self.confirmed = True
                    self.picked_colors = True
                    self.colors += 1
                    lower = self.current_color_lower.copy()
                    upper = self.current_color_upper.copy()
                    self.lower.append(lower)
                    self.upper.append(upper)
                    break
            
            if self.confirmed:
                frame = self.bgr.copy()
                cv2.rectangle(frame, (0, 0), (255, 255), (240, 240, 240), cv2.FILLED)
                cv2.putText(frame, "Pick more? (Y/N)", (138 - self.default_text_width, 128 - self.default_text_height), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 1)
                cv2.imshow("SummitCV: Color Picker", frame)
                while True:
                    cv2.setTrackbarPos("Hue", "SummitCV: Color Picker", self.hue) 
                    cv2.setTrackbarPos("S/V Range", "SummitCV: Color Picker", self.sat_val_tolerance) 
                    cv2.setTrackbarPos("Hue Range", "SummitCV: Color Picker", self.hue_tolerance) 

                    key = cv2.waitKey(1) & 0xFF
                    
                    if key == ord("n") or key == ord("N"):
                        self.selected = False
                        self.locked = False
                        self.done = True
                        cv2.destroyWindow("SummitCV: Color Picker")
                        
                        break
                                
                    elif key == ord('y') or key == ord('Y'):
                        self.confirmed = False
                        self.selected = False
                        self.locked = False
                        break
            else:
                frame = self.bgr.copy()
                cv2.rectangle(frame, (0, 0), (255, 255), (240, 240, 240), cv2.FILLED)
                cv2.putText(frame, "Pick again? (Y/N)", (138 - self.default_text_width, 128 - self.default_text_height), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 1)
                cv2.imshow("SummitCV: Color Picker", frame)
                while True:
                    cv2.setTrackbarPos("Hue", "SummitCV: Color Picker", self.hue) 
                    cv2.setTrackbarPos("S/V Range", "SummitCV: Color Picker", self.sat_val_tolerance) 
                    cv2.setTrackbarPos("Hue Range", "SummitCV: Color Picker", self.hue_tolerance) 
    
                    key = cv2.waitKey(1) & 0xFF
                    
                    if key == ord("n") or key == ord("N"):
                        self.done = True
                        self.selected = False
                        self.locked = False
                        cv2.destroyWindow("SummitCV: Color Picker")
                        self.quit = True
                        break
                                
                    elif key == ord('y') or key == ord('Y'):
                        self.selected = False
                        self.locked = False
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
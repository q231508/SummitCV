import sys
import time
import cv2

import pygetwindow as gw
import keyboard

from .source_window import *
from .computer_vision_window import *

class SummitCV():
    def __init__(self, title=None, config=None):
        try:
            self.t = time.time()
            self.source = SourceWindow(title)
            self.computer_vision_window = ComputerVisionWindow(config)
            self.quit = False
        except:
            self.quit = True
            
    def run_system(self):
        """
        The frame display loop for SummitCV.
        
        Grabs a frame from the source up to 60x per second.
        
        When a frame cannot be grabbed, users can choose a new source.
        
        If the user opts not to, then the system exists.
        """
        diff = time.time() - self.t
        if (time.time() - self.t) >= 1/60:
            self.t = time.time()
            fps = (60//diff) // 100
            try:
                screenshot = self.source.get_source_screenshot()
            except:
                if not self.source.quit:
                    try:
                        new_source = SourceWindow()
                        if new_source.window is not None:
                            self.source = new_source
                        screenshot = self.source.get_source_screenshot()
                    except:
                        sys.exit()
                else:
                    sys.exit()

            frame = self.computer_vision_window.screenshot_to_bgr(screenshot)
            self.computer_vision_window.check_for_calibrations(frame)
            self.computer_vision_window.display_frame(fps)
        
    def process_key(self, key):    
        """
        Processes incoming key presses
        """
        if gw.getActiveWindow().title == "SummitCV":
            if not self.computer_vision_window.typing:
                if key == ord("q") or key == 27 or keyboard.is_pressed("q") or keyboard.is_pressed("Q"):
                    self.quit = True

                if key != 255:  
                    if key == ord("n") or key == ord("N"):
                        self.computer_vision_window.create_tracking_window()
                        
                    elif keyboard.is_pressed("left"):
                        self.computer_vision_window.select_left_tracking_window()

                    elif keyboard.is_pressed("right"):
                        self.computer_vision_window.select_right_tracking_window()
                    
                    elif  key == ord("x") or key == ord("X"):
                        self.computer_vision_window.delete_tracking_window()
                    
                    elif key == ord("c") or key == ord("C"):
                        self.computer_vision_window.change_colormap()
                        
                    elif key == ord("d") or key == ord("D"):
                        self.computer_vision_window.change_display_mode()
                        
                    elif key == ord("t") or key == ord("T"):
                        self.computer_vision_window.change_current_window_tracking_method()
                        
                    elif key == ord("h") or key == ord("H"):
                        self.computer_vision_window.hide_tracking_window()
                    
                    elif key == ord("m") or key == ord("M"):
                        self.computer_vision_window.change_mask()
                    
                    elif key == ord("s") or key == ord("S"):
                        try:
                            new_source = SourceWindow()
                            if new_source.window is not None:
                                self.source = new_source
                        except:
                            pass
                    
                    elif keyboard.is_pressed("3"):
                        self.computer_vision_window.hide_controls = not self.computer_vision_window.hide_controls
                    
                    elif keyboard.is_pressed("2"):
                        self.computer_vision_window.hide_ui = not self.computer_vision_window.hide_ui

                    elif keyboard.is_pressed("1"):
                        self.computer_vision_window.page+=1
                        self.computer_vision_window.page%=3
                        
                    

            else:
                self.computer_vision_window.change_label(key)
        
if __name__ == "__main__":
    summitcv = SummitCV()
    try:
        while not summitcv.quit:
            summitcv.run_system()
        
            # q or Esc to quit
            key = cv2.waitKey(1) & 0xFF

            if key != 255:  
                summitcv.process_key(key)
    finally:
        cv2.destroyAllWindows()

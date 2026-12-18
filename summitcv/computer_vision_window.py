import time
import cv2
import numpy as np
import pygetwindow as gw
import keyboard

from .color_picker import *
from .source_window import *
from .tracking_window import *

class ComputerVisionWindow():
    """
    Where all the magic happens.
    
    This class is the window created after choosing a source.
    """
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
        self.display_modes = ["normal", "backprojection", "segmented"]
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
        self.hide_ui = False
        self.hide_controls = False
        self.page = 0
    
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
        
        Once calibrated, the tracking window is drawn onto the frame.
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
    
    def display_frame(self, fps=None):
        """
        Displays current frame to the user.
        
        Swaps between a normal display and a color mapped display
        """
        if len(self.tracking_windows.values()) > 0:
            tracking_window = self.tracking_windows[self.current_tracking_window_id]
                
            if self.color_maps[self.current_color_map_id] is not None:
                                    tracking_window.dest = cv2.applyColorMap(tracking_window.dest, self.color_maps[self.current_color_map_id])                                            
        
            if self.display_modes[self.current_display_mode] == "backprojection":
                self.build_ui(tracking_window.dest, fps)
                cv2.imshow("SummitCV", tracking_window.dest)
            elif self.display_modes[self.current_display_mode] == "segmented":
                mask = tracking_window.build_mask(cv2.cvtColor(self.frame, cv2.COLOR_BGR2HSV), tracking_window.lower, tracking_window.upper, tracking_window.mask_size)
                mask_preview = np.full_like(self.frame, 200)
                mask_preview[mask > 0] = self.frame[mask > 0]
                self.build_ui(mask_preview, fps)
                cv2.imshow("SummitCV", mask_preview)
            else:
                self.build_ui(self.frame, fps)
                cv2.imshow("SummitCV", self.frame)
        else:
            self.build_ui(self.frame, fps)
            cv2.imshow("SummitCV", self.frame)
        
        
    def build_ui(self, frame, fps=None):
        """
        Creates the system UI
        
        Informs the user on what the system controls are.
        
        Some controls are greyed out when not available
        """
        if not self.hide_ui:
            text_color = (255,255,255)
            if fps is not None:
                cv2.putText(frame, f"{fps} FPS", (0, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 100, cv2.LINE_AA)
                cv2.putText(frame, f"{fps} FPS", (0, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2, cv2.LINE_AA)

            if not self.hide_controls:
                if self.page == 0:
                    if len(self.tracking_windows) > 0:
                        text_color = (255,255,255)
                    else:
                        text_color = (190, 190, 190)
                   
                    cv2.putText(frame, "[DOUBLE CLICK + TYPE] Change Current Tracking Window Label", (0, frame.shape[0]-10), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "[DOUBLE CLICK + TYPE] Change Current Tracking Window Label", (0, frame.shape[0]-10), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)
                    cv2.putText(frame, "[CLICK + DRAG] Reposition Current Tracking Window", (0, frame.shape[0]-30), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "[CLICK + DRAG] Reposition Current Tracking Window", (0, frame.shape[0]-30), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)
                    cv2.putText(frame, "[LEFT/RIGHT] Navigate Tracking Windows", (0, frame.shape[0]-50), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "[LEFT/RIGHT] Navigate Tracking Windows", (0, frame.shape[0]-50), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)       
                    cv2.putText(frame, "[H] Hide/Show Current Tracking Window", (0, frame.shape[0]-70), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "[H] Hide/Show Current Tracking WIndow", (0, frame.shape[0]-70), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)
                    cv2.putText(frame, "[X] Delete Current Tracking Window", (0, frame.shape[0]-90), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "[X] Delete Current Tracking WIndow", (0, frame.shape[0]-90), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)
                    cv2.putText(frame, "[T] Change Current Tracking Method", (0, frame.shape[0]-110), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "[T] Change Current Tracking Method", (0, frame.shape[0]-110), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)
                    cv2.putText(frame, "[M] Change Current Window Mask", (0, frame.shape[0]-130), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "[M] Change Current Window Mask", (0, frame.shape[0]-130), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)

                    text_color = (255,255,255)
                    cv2.putText(frame, "[N] Create New Tracking Window", (0, frame.shape[0]-150), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "[N] Create New Tracking WIndow", (0, frame.shape[0]-150), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)
                    
                    if len(self.tracking_windows) > 0:
                        text_color = (255,255,255)
                    else:
                        text_color = (190, 190, 190)
                    cv2.putText(frame, "[D] Change Display Mode", (0, frame.shape[0]-170), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "[D] Change Display Mode", (0, frame.shape[0]-170), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)
                    cv2.putText(frame, "[C] Change Colormap", (0, frame.shape[0]-190), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "[C] Change Colormap", (0, frame.shape[0]-190), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)
                    
                    text_color = (255,255,255)
                    cv2.putText(frame, "[S] Change Source", (0, frame.shape[0]-210), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "[S] Change Source", (0, frame.shape[0]-210), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)
                
                elif self.page == 1:
                    cv2.putText(frame, "[CLICK+DRAG Image] Sample Color From Source Image", (0, frame.shape[0]-110), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "[CLICK+DRAG Image] Sample Color From Source Image", (0, frame.shape[0]-110), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)

                    cv2.putText(frame, "[CLICK Image] Sample Color From Source Image", (0, frame.shape[0]-130), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "[CLICK Image] Sample Color From Source Image", (0, frame.shape[0]-130), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)
                   
                    cv2.putText(frame, "[HOVER over Color Wheel] Choose Color", (0, frame.shape[0]-150), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "[HOVER over Color Wheel] Choose Color", (0, frame.shape[0]-150), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)

                    cv2.putText(frame, "[CLICK Color Wheel] Lock/Unlock Color", (0, frame.shape[0]-170), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "[CLICK Color Wheel] Lock/Unlock Color", (0, frame.shape[0]-170), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)
                    cv2.putText(frame, "[ENTER] Select Color", (0, frame.shape[0]-190), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "[ENTER] Select Color", (0, frame.shape[0]-190), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)
                    
                    cv2.putText(frame, "[L] Lock/Unlock Color", (0, frame.shape[0]-210), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "[L] Lock/Unlock Color", (0, frame.shape[0]-210), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)
               
                elif self.page == 2:
                    cv2.putText(frame, "4. [CLICK+DRAG] Draw the desired tracking window around the target", (0, frame.shape[0]-150), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "4. [CLICK+DRAG] Draw the desired tracking window around the target", (0, frame.shape[0]-150), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)

                    cv2.putText(frame, "3. Pick at least one color", (0, frame.shape[0]-170), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "3. Pick at least one color", (0, frame.shape[0]-170), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)
                    cv2.putText(frame, "2. Choose mask colors.", (0, frame.shape[0]-190), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "2. Choose mask colors.", (0, frame.shape[0]-190), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)
                    
                    cv2.putText(frame, "1. Press [N]", (0, frame.shape[0]-210), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                    cv2.putText(frame, "1. Press [N]", (0, frame.shape[0]-210), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)
         
            cv2.putText(frame, "[3] Hide/Show Controls", (0, frame.shape[0]-250), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
            cv2.putText(frame, "[3] Hide/Show Controls", (0, frame.shape[0]-250), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)        
            cv2.putText(frame, "[2] Hide/Show UI", (0, frame.shape[0]-270), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
            cv2.putText(frame, "[2] Hide/Show UI", (0, frame.shape[0]-270), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)        
            cv2.putText(frame, f"[1] Next Page [{self.page+1}/3]", (0, frame.shape[0]-290), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
            cv2.putText(frame, f"[1] Next Page [{self.page+1}/3]", (0, frame.shape[0]-290), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)        
            cv2.putText(frame, "[Q] Quit", (0, frame.shape[0]-310), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
            cv2.putText(frame, "[Q] Quit", (0, frame.shape[0]-310), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)        
            
            if self.page == 0:
                cv2.putText(frame, "System Controls:", (0, frame.shape[0]-330), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                cv2.putText(frame, "System Controls:", (0, frame.shape[0]-330), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)
            
            elif self.page == 1:
                cv2.putText(frame, "Color Picker Controls:", (0, frame.shape[0]-330), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                cv2.putText(frame, "Color Picker Controls:", (0, frame.shape[0]-330), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)
            
            elif self.page == 2:
                cv2.putText(frame, "Tracking Window Creation Instructions:", (0, frame.shape[0]-330), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 100, cv2.LINE_AA)
                cv2.putText(frame, "Tracking Window Creation Instructions", (0, frame.shape[0]-330), cv2.FONT_HERSHEY_SIMPLEX, .6, text_color, 2, cv2.LINE_AA)

    def calibrate_window_size(self, tracking_window, color_change=None):
        """
        This function is used when drawing the tracking window size for the first time.
        
        Allows the user to specify the size and location of the tracking window around the target.
        """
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
        """
        The associated callback used when drawing a tracking window's size.
        
        Ensures the window is created within the bounds of the SummitCV window.
        
        Additionally, this callback is used for window dragging and label changing.
        
        Ensures that only the currently selected window can be dragged, or have its label changed.
        """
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
        """
        Draws each tracking window onto the frame.
        
        Applies a color to the window based on if it is currently selected, being hovered over, or not selected
        """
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
                f"Center: {tracking_window.center_x}x, {tracking_window.center_y}y ID: {tracking_window.id}",
                (tracking_window.x, tracking_window.y + tracking_window.h + 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                tracking_window.color,
                2
            )  

            cv2.putText(
                frame,
                f"Method: {tracking_window.tracking_method[tracking_window.current_tracking_method_id]}",
                (tracking_window.x, tracking_window.y + tracking_window.h + 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                tracking_window.color,
                2
            )  

    def dummy_callback(self, event, x, y, flags, param):
        """
        An empty callback function
        
        Used only when we want to stop handling clicks on a specific window
        """
        pass
    
    def create_tracking_window(self):
        """
        The tracking window creation function
        
        Picks a color first, then clears the callback.
        
        If colors were picked, then asks the user to create the tracking window.
        
        If the window is an invalid size, the window is deleted.
        """
        color_picker = ColorPicker(self.frame)
        self.create_mask(color_picker)
        cv2.setMouseCallback("SummitCV", self.dummy_callback)
        if color_picker.picked_colors and color_picker.done:
            
            tracking_window = self.create_window(color_picker)
            self.calibrate_window_size(tracking_window)
            if tracking_window.initial_w <= 0 or tracking_window.initial_h <= 0:
                self.delete_tracking_window(tracking_window.id)
                self.next_available_id -= 1
            else:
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
        """
        Creates the mask that will be used by the tracking window
        """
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
    
    def change_mask(self):
        """
        Allows the user to change the current mask of the currently selected tracking window
        """
        if len(self.tracking_windows) > 0:
            tracking_window = self.get_current_tracking_window()
            color_picker = ColorPicker(self.frame)
            self.create_mask(color_picker)
            if color_picker.picked_colors and color_picker.done:
                tracking_window.changing_mask = True
                tracking_window.lower = color_picker.lower
                tracking_window.upper = color_picker.upper
                tracking_window.mask_size = len(color_picker.lower)
                tracking_window.update_roi(self.frame)
    
    def create_window(self, color_picker):
        """
        Creates the tracking window object, connecting the window to the doubly linked dictionary.
        """
        previous_window = self.get_last_window()
        
        tracking_window = TrackingWindow(self.next_available_id, color_picker.lower, color_picker.upper, color_picker.colors)
        tracking_window.colors_picked = True
        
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

        self.tracking_windows[self.next_available_id] = tracking_window

        self.next_available_id+=1

        return tracking_window
        

    def get_last_window(self):
        """
        Gets the tracking window with the highest ID
        """
        if len(self.tracking_windows) > 0:
            last_id = next(reversed(self.tracking_windows))
            last_window = self.tracking_windows[last_id]
            return last_window
        else:
            return None
    
    def get_tracking_window_by_id(self, id):
        """
        Gets tracking window by id
        """
        tracking_window = self.tracking_windows[id]
        return tracking_window

    
    def get_current_tracking_window(self):
        """
        Gets the current tracking window
        """
        tracking_window = self.tracking_windows[self.current_tracking_window_id]
        return tracking_window
        
    def select_left_tracking_window(self):
        """
        Allows the user to select the window to the left of the current one.
        
        If the current window is the leftmost, this function wraps around to the rightmost window
        """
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
        """
        Allows the user to select the window to the right of the current one.
        
        If the current window is the rightmost, this function wraps around to the leftmost window
        """      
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

    def delete_tracking_window(self, id=None):
        """
        Deletes the current tracking window.
        
        Updates the doubly linked dictionary to ensure left/right navigation still works
        
        If an id is provided, this function will delete that specific window
        """
        if len(self.tracking_windows) > 0:

            if id is None:
                removed_window = self.get_current_tracking_window()
            else:
                removed_window = self.get_tracking_window_by_id(id)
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
            cv2.setMouseCallback("SummitCV", self.dummy_callback)
    
    def hide_tracking_window(self):
        """
        Hides the current tracking window
        """
        tracking_window = self.get_current_tracking_window()
        tracking_window.hide = not tracking_window.hide
        if tracking_window.hide:
            message = "Tracking window hidden"
        else:
            message = "Tracking window shown"
    
    def change_current_window_tracking_method(self):
        """
        Changes the tracking method of the current tracking window
        """
        tracking_window = self.get_current_tracking_window()
        tracking_window.new_tracking_method = True
        tracking_window.current_tracking_method_id = (tracking_window.current_tracking_method_id + 1) % len(tracking_window.tracking_method)

    def change_display_mode(self):
        """
        Changes the display of the SummitCV window (normal vs backprojection)
        """
        self.current_display_mode = (self.current_display_mode + 1) % len(self.display_modes)

    def change_colormap(self):
        """
        Changes the colormapping of the backprojection display
        """
        if self.display_modes[self.current_display_mode] == "backprojection":
            self.current_color_map_id = (self.current_color_map_id + 1) % len(self.color_maps)
            self.message = f"Switched to color map: {self.color_map_names[self.color_maps[self.current_color_map_id]]}"
    
    def change_label(self, key):
        """
        Changes the label of the current tracking window
        """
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

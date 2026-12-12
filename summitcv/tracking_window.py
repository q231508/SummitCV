import cv2
import numpy as np
from .source_window import *
from .computer_vision_window import *

class TrackingWindow():
    """
    The tracking window class.
    
    These are the colored windows used to track objects as the move in the source.
    """
    def __init__(self, id, lower, upper, mask_size):
        self.term_crit = (
            cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT,
            10,
            1,
        )
        self.id = id
        self.calibrated = False
        self.colors_picked = False
        self.lower = lower
        self.upper = upper
        self.initial_x = 0
        self.initial_y = 0
        self.initial_w = 0
        self.initial_h = 0
        self.start_point = (0, 0)
        self.current_point = (0, 0)
        self.track_window = (0, 0, 0, 0)
        self.camshift_track_window = (0, 0, 0, 0)
        self.meanshift_track_window = (0, 0, 0, 0)
        self.x = 0
        self.y = 0
        self.w = 0
        self.h = 0
        self.center_x = 0
        self.center_y = 0
        self.track_box = None
        self.mask_size = mask_size
        self.tracking_method = ["MeanShift", "CamShift"]
        self.current_tracking_method_id = 0
        
        self.roi = None
        self.roi_hist = None
        self.roi_mask = None
        self.roi_hsv = None
        self.live_mask = None
        self.sv_floor = None
        self.SV_FLOOR_LOWER = (0, 60, 60)
        self.SV_FLOOR_UPPER = (179, 255, 255)
        self.dest = None
        
        self.selected = False
        self.hide = False
        self.label = f"Tracking Window {self.id}"
        
        self.next = None
        self.prev = None
        self.new_tracking_method = False
        self.dragging = False
        self.hovering = False
        
        self.color = None
        self.change_label = False
        self.changing_mask = False


    
    def update_roi(self, frame):
        """
        Updates the tracking window's region of interest.
        
        When changing mask colors, this function ensures the window remains in it's current positions.
        """

        if self.changing_mask:
            self.changing_mask = False
            if self.tracking_method[self.current_tracking_method_id] == "MeanShift": 
                x, y, w, h = self.meanshift_track_window
            elif self.tracking_method[self.current_tracking_method_id] == "CamShift":
                x, y, w, h = self.camshift_track_window
        else:
            x, y, w, h = self.track_window
        self.roi = frame[y:y+h, x:x+w]
        self.roi_hsv = cv2.cvtColor(self.roi, cv2.COLOR_BGR2HSV)
        self.live_mask = self.build_mask(self.roi_hsv, self.lower, self.upper, self.mask_size)
        #self.sv_floor = cv2.inRange(self.roi_hsv, self.SV_FLOOR_LOWER, self.SV_FLOOR_UPPER)
        #self.live_mask = cv2.bitwise_and(self.live_mask, self.sv_floor)
        self.roi_mask = self.live_mask
        self.roi_hist = cv2.calcHist([self.roi_hsv], [0, 1], self.roi_mask, [30, 32], [0, 180, 0, 256])
        cv2.normalize(self.roi_hist, self.roi_hist, 0, 255, cv2.NORM_MINMAX)
            
    def build_mask(self, hsv, lower, upper, mask_size):
        """
        Builds the tracking window color mask.
        """
        
        for i in range(mask_size):
            lower_bound = np.array(lower[i], dtype=np.uint8)
            upper_bound = np.array(upper[i], dtype=np.uint8)
            range_mask = cv2.inRange(hsv, lower_bound, upper_bound)
            if i == 0:
                combined_mask = range_mask
            else:
                combined_mask = cv2.bitwise_or(combined_mask, range_mask)
        return combined_mask
    
    def draw_tracking_window(self):
        """
        Draws the actual tracking window onto it's backprojection.
        
        Uses meanshift as an anchor. Allowing each tracking method to start from where meanshift left off.
        
        Prevents the tracking method from updating window position when the window is being dragged or label being changed.
        """
        if not self.dragging and not self.change_label:
            _, self.meanshift_track_window = cv2.meanShift(self.dest, self.meanshift_track_window, self.term_crit)

            if self.tracking_method[self.current_tracking_method_id] == "CamShift":
                if self.new_tracking_method:
                    self.track_box, self.camshift_track_window = cv2.CamShift(self.dest, self.meanshift_track_window, self.term_crit)
                    self.new_tracking_method = not self.new_tracking_method
                else:
                    self.track_box, self.camshift_track_window = cv2.CamShift(self.dest, self.camshift_track_window, self.term_crit)


        if not self.hide:
            if self.tracking_method[self.current_tracking_method_id] == "MeanShift": 
                self.x, self.y, self.w, self.h = self.meanshift_track_window
                cv2.rectangle(
                    self.dest,
                    (self.x, self.y),
                    (self.x + self.w, self.y + self.h),
                    (255, 0, 0),  # Blue 
                    2
                )
                
            elif self.tracking_method[self.current_tracking_method_id] == "CamShift":
                self.x, self.y, self.w, self.h = self.camshift_track_window
                pts = cv2.boxPoints(self.track_box);
                pts = np.round(pts).astype(np.int32)
                cv2.polylines(
                        self.dest,
                        [pts],
                        True,
                        (255, 0, 0),  # Blue
                        2
                    )
                                
            self.center_x = self.x + self.w // 2
            self.center_y = self.y + self.h // 2
            cv2.circle(
                self.dest,
                (self.center_x, self.center_y),
                4,
                (255, 0, 0),  # Blue 
                -1
            )
            
            if self.change_label:
                text_color = (0, 0, 0)
                
                (label_width, label_height), _ = cv2.getTextSize(
                    self.label,
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    2
                )
                cv2.rectangle(
                    self.dest,
                    (self.x, self.y - 10 - label_height),
                    (self.x + label_width, self.y - 10),
                    (255, 0, 0),
                    cv2.FILLED
                )  
            else:
                text_color = (255, 255, 255)

            cv2.putText(
                self.dest,
                self.label,
                (self.x, self.y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                text_color,
                2
            )  


            cv2.putText(
                self.dest,
                f"Center: {self.center_x}x, {self.center_y}y ID: {self.id}",
                (self.x, self.y + self.h + 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 0, 0),
                2
            )  

            cv2.putText(
                self.dest,
                f"Method: {self.tracking_method[self.current_tracking_method_id]}",
                (self.x, self.y + self.h + 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 0, 0),
                2
            )  
                
if __name__ == "__main__":
    pass
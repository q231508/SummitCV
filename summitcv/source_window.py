import time
import cv2
import numpy as np
import pygetwindow as gw
import mss
import keyboard

from .monitor import Monitor

class Source():
    """
    Source class.
    
    Every source title listed in the source selector belongs to this class.
    """
    def __init__(self, title, id, width, height, x, y, initial_source_id, max_visible_sources, copy_id):
        self.source_title = title
        self.id = id
        self.x = x
        self.y = y + (id * height) - (initial_source_id * height)  # Adjust the y position based on the index
        self.min_y = y
        self.copy_id = copy_id
        self.initial_source_id = initial_source_id
        self.height = height
        self.width = width
        self.max_visible_sources = max_visible_sources
        self.selected = False

    def draw(self, frame, current_source_id, source_window_height):
        """
        Determines if a source will be drawn onto the source box.
        
        When the user scrolls past the total number of visible sources, 
        each source moves up/down in response. Sources who land within the
        visible range are then shown to the user.
        
        Applieds a blue background to the currently selected source.
        """
        
        if current_source_id >= self.max_visible_sources:
            y = self.y - (current_source_id - self.max_visible_sources) * self.height  # Adjust the y position based on the current source ID
        else:
            y = self.y
        
        if y + source_window_height//4 > frame.shape[0] or y < self.min_y:  # Check if the text will go out of bounds
            return  # Skip drawing if it will go out of bounds
        else:
            if self.id == current_source_id:
                self.selected = True
                cv2.rectangle(frame, (self.x - 5, y), (self.x + self.width + 5, y - self.height), (255, 0, 0), cv2.FILLED)
            else:
                self.selected = False
            cv2.putText(frame, self.source_title, (self.x, y), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 1)


class SourceBox():
    """
    The visible area in which sources are listed.
    """
    def __init__(self, width, height, current_source_id):
        self.sources = {}
        self.source_window_width = width
        self.source_window_height = height
        self.current_source_id = current_source_id

    def get_all_sources(self, current_source_id=None):
        """
        Creates a dictionary with all active windows
        """
        self.sources.clear()  # Clear the sources dictionary before populating it
        if current_source_id is not None:
            self.current_source_id = current_source_id
        index = 0
        windows = gw.getAllTitles()
        windows.sort()
        longest_title = max(windows, key=len)
        (text_width, text_height), baseline = cv2.getTextSize(
            longest_title[:100],
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            2
        )
        text_height += baseline + 10  # Add some padding to the height
        x = (self.source_window_width - text_width) // 2
        y = (self.source_window_height) // 6
        
        copy_id = 0
        last_title = None
        
        max_visible_sources = (self.source_window_height - y - self.source_window_height // 4) // text_height  # Calculate the maximum number of sources that can be displayed without going out of bounds
        
        for window in windows:
            if window.strip() != "":
                if window == last_title:
                    copy_id += 1
                else:
                    copy_id = 0
                self.sources[index] = Source(window, index, 
                                            text_width,
                                            text_height, 
                                            x, y, self.current_source_id, max_visible_sources, copy_id)
                index += 1
                last_title = window
        #print(self.sources.keys())
    
    def draw_sources(self, frame, current_source_id):
        """
        Draws all active sources on the frame
        """
        self.current_source_id = current_source_id
        for index, source in self.sources.items():
            source.draw(frame, current_source_id, self.source_window_height)




class SearchBar():
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        self.text = ""
        self.font_scale = 1
        self.thickness = 2
        self.font = cv2.FONT_HERSHEY_SIMPLEX
        (self.text_width, self.text_height), self.baseline = cv2.getTextSize(
            self.text,
            self.font,
            self.font_scale,
            self.thickness
        )
        self.text_x = (self.width - self.text_width) // 2
        self.text_y = (self.height + self.text_height) // 2 - 200
    
    #TODO: Implement the search bar functionality to filter the sources based on user input.
    

class SourceWindow():
    """
    This is the class that handles the source window selection and management.
    
    It allows the user to select a source window from all active windows, and then focuses on that window.
    """
    def __init__(self, title=None, file=None):
        self.config_file = file
        self.source_title = title
        self.monitor = Monitor()
        self.width = self.monitor.width // 2  -10
        self.height = self.monitor.height // 2
        self.sources = {}
        self.default_text = "Select Source Window"
        (self.default_text_width, self.default_text_height), self.default_baseline = cv2.getTextSize(
            self.default_text,
            cv2.FONT_HERSHEY_SIMPLEX,
            1,  # font scale
            2   # thickness
        )
        self.default_text_x = (self.width - self.default_text_width) // 2
        self.default_text_y = (self.height + self.default_text_height) // 2 - 200
        self.confirmation_text = "Do you want to select this source? (Y/N)"
        (self.confirmation_text_width, self.confirmation_text_height), self.confirmation_baseline = cv2.getTextSize(
            self.confirmation_text,
            cv2.FONT_HERSHEY_SIMPLEX,
            1,  # font scale
            2   # thickness
        )
        self.confirmation_text_x = (self.width - self.confirmation_text_width) // 2
        self.confirmation_text_y = (self.height + self.confirmation_text_height) // 2 - 200
        (self.loading_text_width, self.loading_text_height), self.loading_baseline = cv2.getTextSize(
            "Loading source...",
            cv2.FONT_HERSHEY_SIMPLEX,
            1,  # font scale
            2   # thickness
        )
        self.loading_text_x = (self.width - self.loading_text_width) // 2
        self.loading_text_y = (self.height + self.loading_text_height) // 2 - 200
        self.frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        self.current_source_id = 0
        self.old_source_id = -1        
        self.source_box = None
        self.old_scroll_value = 0
        self.trackbar = False
        self.error = False
        self.error_text = ""
        self.windows = None
        self.selected_manually = False
        self.screenshotter = mss.MSS()
        self.window = None
        self.quit = False
        self.find_source()
        


       
        
        
    
    def find_source(self):
        """
        The first of two source finding functions. 
        
        When provided with a unique, valid source title on creation, this function finds the source window.
        
        Resizes the source window to a provided size if available, otherwise resizes to a quarter of the primary monitor's size.
        """
        try:
            self.windows = gw.getWindowsWithTitle(self.source_title)
            if len(self.windows) > 1 or len(self.windows) == 0 or self.windows is None:
                self.no_source()
            else:
                if self.windows[0].isMinimized:
                    self.windows[0].restore()
                    time.sleep(0.5)
                    
                try:
                    size = open(self.config_file, "r")
                    dims = size.readlines()
                    if dims[2] == "y":
                        self.windows[0].resizeTo(int(dims[0]), int(dims[1]))
                    size.close()
                except:
                    self.windows[0].resizeTo(self.width, self.height)
                    
                self.windows[0].moveTo(0, 0)
                self.window = self.windows[0]
                
                return self.windows[0]
        except:
            self.no_source()


    def find_manual_source(self, index=0):
        """
        The second of two source finding functions. 
        
        Finds the source window manually selected by the user during source selection. 
        
        Resizes the source window to a provided size if available, otherwise resizes to a quarter of the primary monitor's size.
        """
        try:
            self.windows = gw.getWindowsWithTitle(self.source_title)
        except:
            raise Exception("Error looking for window with the title: " + self.source_title)


        #print(len(self.windows))
        if len(self.windows) == 0 or self.windows is None:
            raise Exception("No windows found with the title: " + self.source_title)
                
        else:
            #print(index)
            if self.windows[index].isMinimized:
                self.windows[index].restore()
                time.sleep(0.5)
                
            try:
                size = open(self.config_file, "r")
                dims = size.readlines()
                if dims[2] == "y":
                    self.windows[index].resizeTo(int(dims[0]), int(dims[1]))
                size.close()
            except:
                self.windows[index].resizeTo(self.width, self.height)
                
            self.windows[index].moveTo(0, 0)
            self.window = self.windows[index]
            
            return self.windows[index]

    def no_source(self):
        """
        Allows the user to select one of the active sources.
        
        Uses a trackbar to cycle through each source.
        """
        
        self.source_box = SourceBox(self.width, self.height, self.current_source_id)
        self.source_box.get_all_sources()
        self.selected_manually=True
        
        cv2.namedWindow("SummitCV: Select Source Window", cv2.WINDOW_NORMAL)
        cv2.resizeWindow("SummitCV: Select Source Window", self.width, self.height)
        cv2.moveWindow("SummitCV: Select Source Window", self.monitor.width // 2, 0)
        cv2.setMouseCallback("SummitCV: Select Source Window", self.on_mouse)
        
        if not self.trackbar:
            self.trackbar = True
            cv2.createTrackbar("Source ID", "SummitCV: Select Source Window", 0, len(self.source_box.sources) - 1, self.on_change)
            
        while True:
            key = cv2.waitKey(1) & 0xFF
            if self.current_source_id != self.old_source_id:
                self.old_source_id = self.current_source_id
                self.frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)
                #print(f"Current source ID: {self.current_source_id}")
                self.source_box.draw_sources(self.frame, self.current_source_id)
                cv2.putText(self.frame, self.default_text, (self.default_text_x, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 1)
                cv2.putText(self.frame, f"Source #{self.current_source_id + 1}/{len(self.source_box.sources)}.", (10, self.height), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 1)
                cv2.putText(self.frame, f"Use the UP/DOWN arrow keys or scroll UP/DOWN to navigate through the sources.", (10, self.height - self.height//5 + 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1)
                cv2.putText(self.frame, f"Press ENTER to select the source.", (10, self.height - self.height//5 + 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1)
                cv2.putText(self.frame, f"Press R to refresh sources.", (10, self.height - self.height//5 + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1)
                cv2.putText(self.frame, f"Press Q or ESC to exit.", (10, self.height - self.height//5), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1)
                
                if self.error:
                    cv2.putText(self.frame, self.error_text, (10, self.height - 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 1)
                    
                cv2.imshow("SummitCV: Select Source Window", self.frame)
            
            if key == ord("r") or key == ord("R"):
                self.old_source_id = -1  # Reset the old source ID to force a redraw
                self.current_source_id = 0  # Reset the current source ID to the first source
                self.source_box.get_all_sources(self.current_source_id)  # Refresh the sources list

            elif keyboard.is_pressed('enter') and gw.getActiveWindow().title == "SummitCV: Select Source Window":
                text_width, _text_height = self.get_source_title_dimensions()
                self.frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)
                cv2.putText(self.frame, f"Do you want to select this source? (Y/N)", (self.confirmation_text_x, self.confirmation_text_y), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 1)
                cv2.putText(self.frame, f"{self.source_box.sources[self.current_source_id].source_title}", (self.width // 2 - text_width // 2, self.height // 2), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 1)
                cv2.imshow("SummitCV: Select Source Window", self.frame)
                while True:
                    key = cv2.waitKey(1) & 0xFF
                    if key == ord('y') or key == ord('Y'):
                        
                        try:
                            self.error = False
                            self.source_title = self.source_box.sources[self.current_source_id].source_title
                            copy_id = self.source_box.sources[self.current_source_id].copy_id
                            self.window = self.find_manual_source(copy_id)
                            self.activate_source()
                            self.old_source_id = -1  # Reset the old source ID to force a redraw
                            self.current_source_id = 0  # Reset the current source ID to the first source
                            cv2.destroyWindow("SummitCV: Select Source Window")
                            return
                        except:
                            self.error = True
                            self.error_text = "Error: Could not use the selected source. Please select another source."
                            self.old_source_id = -1  # Reset the old source ID to force a redraw
                            self.current_source_id = 0  # Reset the current source ID to the first source
                            self.source_box.get_all_sources(self.current_source_id)  # Refresh the sources list
                            break
                            
                    elif key == ord('n') or key == ord('N'):
                        self.old_source_id = -1  # Reset the old source ID to force a redraw
                        self.current_source_id = 0  # Reset the current source ID to the first source
                        self.source_box.get_all_sources(self.current_source_id)  # Refresh the sources list
                        
                        break  # return to the source selection
                    
                    elif key == ord('q') or key == ord('Q') or key == 27:  # 'q', 'Q', or ESC key
                        self.window = None
                        
                        cv2.destroyWindow("SummitCV: Select Source Window")
                        self.quit = True
                        raise Exception
                        
            elif keyboard.is_pressed('down') and gw.getActiveWindow().title == "SummitCV: Select Source Window":
                if self.current_source_id < len(self.source_box.sources) - 1:
                    self.current_source_id += 1
                    cv2.setTrackbarPos("Source ID", "SummitCV: Select Source Window", self.current_source_id)
                    time.sleep(0.1)  # delay to prevent rapid changes
            elif keyboard.is_pressed('up') and gw.getActiveWindow().title == "SummitCV: Select Source Window":
                if self.current_source_id > 0:
                    self.current_source_id -= 1
                    cv2.setTrackbarPos("Source ID", "SummitCV: Select Source Window", self.current_source_id)
                    time.sleep(0.1)  # delay to prevent rapid changes
            
            elif key == ord('q') or key == ord('Q') or key == 27:  # 'q', 'Q', or ESC key
                self.window = None
                cv2.destroyWindow("SummitCV: Select Source Window")
                self.quit = True
                return

    def on_mouse(self, event, x, y, flags, param):
        """
        The source slection window's mouse callback function.
        
        When the user scrolls with their mouse, this function shifts the current selected source accordingly.
        """
        if event == cv2.EVENT_MOUSEWHEEL:
            delta = (flags >> 16) & 0xFFFF
            if delta >= 0x8000:  # convert signed 16-bit value
                delta -= 0x10000

            if delta < -10 and self.current_source_id < len(self.source_box.sources) - 1:
                #print("Scroll up")
                self.current_source_id += 1
            elif delta > 10 and self.current_source_id > 0:
                #print("Scroll down")
                self.current_source_id -= 1
        return

    def on_change(self, value):
        """
        Executes when the source slider changes values.
        """
        self.current_source_id = value
        #print(f"Trackbar value changed to: {value}")
        return
            
            
    def activate_source(self):
        """
        Focuses the source window
        """
        self.window.activate()
        time.sleep(0.5)
        return
    
    def get_source_title_dimensions(self):
        """
        Returns the dimensions of the currently selected source window's title.
        """
        (text_width, text_height), baseline = cv2.getTextSize(
            self.source_box.sources[self.current_source_id].source_title,
            cv2.FONT_HERSHEY_SIMPLEX,
            1,  # font scale
            2   # thickness
        )
        return text_width, text_height
    
    def get_source_screenshot(self):
        """
        Gets a screenshot of the source window
        """

        if self.window.width <= 0 or self.window.height <= 0:
            self.error_text = "Error: Source window is minimized or not visible."
            self.error = True
            raise RuntimeError("Source window is minimized or not visible")
        

        monitor = {
            "left": self.window.left ,
            "top": self.window.top,
            "width": self.window.width,
            "height": self.window.height,
        }
        
        return self.screenshotter.grab(monitor)


if __name__ == "__main__":
    source_window = SourceWindow()
    
    
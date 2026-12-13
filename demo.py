import cv2
import sys
import keyboard
from summitcv.summitcv import SummitCV

def main():
    summitcv = SummitCV()
    try:
        while not summitcv.quit:
            summitcv.run_system()
        
            # q or Esc to quit
            key = cv2.waitKey(1) & 0xFF

            if keyboard.is_pressed("ctrl+c"):
                cv2.destroyAllWindows()
                sys.exit()
                            
            elif key != 255:  
                summitcv.process_key(key)
                
    except:
        cv2.destroyAllWindows()
        sys.exit()
    finally:
        cv2.destroyAllWindows()
        sys.exit()

if __name__ == "__main__":
    main()
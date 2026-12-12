import cv2

from summitcv.summitcv import SummitCV

def main():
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

if __name__ == "__main__":
    main()
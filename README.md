# SummitCV v0.0.3 

I haven't started anything on this version yet 

## Disclaimer
This was developed on windows and tested using powershell. 

## Setup

    1. Clone the repository
        git clone https://github.com/q231508/SummitCV.git
    
    2. Move into the SummitCV directory
        cd ~/folder1/folder2/folder3/.../folder999/SummitCV

    3. Create a virtual environment
        python -m venv name
    
    4. Activate the virutal environment
        Powershell: .\name\Scripts\Activate
    
    5. Install requirements
        pip install -r requirements.txt
    
    6. Run demo.py
        python demo.py 
    
## Programmatic Setup
```python
import cv2
from summitcv.summitcv import SummitCV

def main():
    summitcv = SummitCV()
    try:
        while not summitcv.quit:
            summitcv.run_system()

            key = cv2.waitKey(1) & 0xFF

            if key != 255:  
                summitcv.process_key(key)
                
    except:
        cv2.destroyAllWindows()
        sys.exit()
        
    finally:
        cv2.destroyAllWindows()
        sys.exit()

if __name__ == "__main__":
    main()
```


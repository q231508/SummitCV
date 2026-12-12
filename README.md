# SummitCV v0.0.2
The biggest issue with v0.0.1 was that controls were clunky, and it wasn't clear how each feature worked without context. 

So v0.0.2 had a few big changes:

    1. Turning the system into a GUI

    2. Breaking main (summitcv) into multiple class files for better testing

    3. New functions and classes to clearly define the different pieces of the system

    4. More mouse callbacks :/

v0.0.2 is a big step up from v0.0.1. Having a GUI should make navigating the system feel infinitely better. However, there's always room for improvement. So it'll be something I watch out for during testing.

## Setup
If you just want to try out the tool yourself, the steps are below. I've streamlined it a bit, so getting vision setup should be a bit faster. 

    1. Clone the repository
        git clone https://github.com/q231508/SummitCV.git
    
    2. Move into the SummitCV directory
        cd ~/folder1/folder2/folder3/.../folder999/SummitCV

    3. Create a virtual environment
        python -m venv venv
    
    4. Activate the virutal environment
        Linux: ./venv/bin/activate
        Powershell: .\venv\Scripts\Activate
    
    5. Install requirements
        pip install -r requirements.txt
    
    6. Run demo.py
        python demo.py 
    
## Programmatic Setup
This is the loop I'll be using for testing in the coming weeks. It currently just runs the system. 

```python
import cv2
from summitcv import SummitCV

def main():
    summitcv = SummitCV()
    try:
        while not summitcv.quit:
            summitcv.run_system()

            key = cv2.waitKey(1) & 0xFF

            if key != 255:  
                summitcv.process_key(key)
    finally:
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
```


# SummitCV v0.0.2
The biggest issue with v0.0.1 is that the controls are clunky and not intuitive. To use all features of the system, we require 3 windows open (source, terminal, opencv) which is honestly just poor design. 

So v0.0.2 will see a few big changes:

    Turning the system into a GUI

    Breaking main (summitcv) into multiple files for better testing

    Decoupling "mega" functions into smaller, single issue functions

Decoupling may get pushed to v0.0.3.


# Setup
If you want to try out the tool:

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
    
    6. Run summitcv.py
        python summit_cv.py [name of source window] [# tracking windows] [# colors in each mask] [optional dimensions '.txt' file]
    
    7. Calbirate tracking window size

    8. Pick colors to mask for

    9. Setup is done

### TODO: table of contents, usage guide, examples, gifs, and so on
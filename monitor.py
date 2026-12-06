from screeninfo import get_monitors


class Monitor():
    def __init__(self):
        '''
        Obtains the primary monitor's width and height.
        '''
        
        self.monitor = next((m for m in get_monitors() if m.is_primary), None)

        if self.monitor:
            self.width = self.monitor.width
            self.height = self.monitor.height
            #print(f"Primary monitor: {self.monitor.width} × {self.monitor.height}")
        else:
            raise Exception("No monitor detected.")

if __name__ == "__main__":
    monitor = Monitor()

import sys
from PyQt5.QtWidgets import QApplication, QMainWindow, QLabel, QWidget, QVBoxLayout, QHBoxLayout
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt, QSize, QTimer
import requests
from collections import defaultdict

url = "https://www.rejseplanen.dk/api/nearbyDepartureBoard"

# Parametre for Vestamager  koordinater
params = {
    "accessId": "*******", #Jeg er det sværre forhindret i at dele acessID fra rejseplanen
    "originCoordLat": 55.67751694789796,
    "originCoordLong": 12.51504713868595,
    "type": "DEP",
    "r": 750,  # Radius i meter
    "duration": 30,  # Tidsperiode i minutter
    "format": "json"
}

#Qss stylesheet
def load_stylesheet():
    with open("style.qss", "r") as file:
        return file.read()
stylesheet = load_stylesheet()

#skrollefunktion
class ScrollableBordy(QWidget):
    def __init__(self):
        super().__init__()
        
        self.content_layout = QHBoxLayout()  # Side-by-side layout
        self.content_layout.setSpacing(5)  # 5px padding between boxes
        self.content_layout.setContentsMargins(0, 0, 0, 0)  # No margins
        
        self.startPos = None  # For scrolling
        self.long_press_timer = QTimer()  # For long-press detection
        self.long_press_timer.setSingleShot(True)
        self.long_press_timer.timeout.connect(self.close_application)  # Connect to quit method
        
        # Fetch departures
        afgange_per_stop = self.hent_afgange()
        
        # Set the size of each box
        visible_boxes = 3  # Number of boxes visible at a time
        total_width = 800  # Total width of the visible area
        box_width = (total_width - (visible_boxes - 1) * 5) // visible_boxes  # Calculate box width
        box_height = 440  # Height of each box
        
        # Sort the stops by the number of departures in descending order
        sorted_afgange_per_stop = sorted(afgange_per_stop.items(), key=lambda item: len(item[1]), reverse=True)

        # Create boxes for each departure
        for stopnavn, afgange in sorted_afgange_per_stop:
            # Create a header and a bullet point list
            afgang_tekst = f"""
            <div class="box">
                <div class="header">
                    <h2>{stopnavn}</h2>
                </div>
                <div class="content">
                    <ul>
            """
            for afgang in afgange:
                buslinje = afgang.get("name", "Ukendt Bus")
                tid = afgang.get("time", "Ukendt Tid")[:5]
                destination = afgang.get("direction", "Ukendt Destination")
                
                # Remove text after "via" (case-insensitive)
                if "via" in destination.lower():
                    destination = destination.split("via")[0].strip()
                
                afgang_tekst += f"""
                    <li class="departure-item">
                        <span class="bus-line">{buslinje}</span> til 
                        <span class="destination">{destination}</span><br>
                        <span class="time">kl. {tid}</span>
                    </li>
                """
            
            afgang_tekst += """
                    </ul>
                </div>
            </div>
            """
            
            # Create QLabel with HTML content
            label = QLabel(afgang_tekst)
            label.setFixedSize(box_width, box_height)  # Set each box size
            label.setStyleSheet(stylesheet)
            label.setWordWrap(True)  # Enable text wrapping
            label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
            label.setAttribute(Qt.WA_TransparentForMouseEvents, True)  # Allow scrolling over the box
            self.content_layout.addWidget(label)
        
        # Create a scrollable widget
        self.content_widget = QWidget()
        self.content_widget.setLayout(self.content_layout)
        self.content_widget.setMinimumSize(QSize(len(afgange_per_stop) * (box_width + 5), box_height))  # Ensure the scrollable area is wide enough
        
        # Add the scrollable widget to the main layout
        body_layout = QVBoxLayout()
        body_layout.addWidget(self.content_widget)
        self.setLayout(body_layout)
    
    def hent_afgange(self):
        # Hent rejseplan api
        response = requests.get(url, params=params)
        if response.status_code == 200:
            data = response.json()
            stop_afgange = defaultdict(list)

            # Gennemgang af json og retur af afgange
            for afgang in data.get("Departure", []):
                stopnavn = afgang.get("stop", "Ukendt Stoppested")
                stop_afgange[stopnavn].append(afgang)
                
            return stop_afgange
        return {}
    
    # Handle mouse press for scrolling and long press detection
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.startPos = event.pos()  # Start tracking for scrolling
            self.long_press_timer.start(2000)  # Start timer for 2 seconds

    # Handle mouse movement for scrolling
    def mouseMoveEvent(self, event):
        if self.startPos:
            diff = event.pos() - self.startPos
            self.content_widget.move(self.content_widget.x() + diff.x(), self.content_widget.y())
            self.startPos = event.pos()

    # Handle mouse release to stop scrolling and long press detection
    def mouseReleaseEvent(self, event):
        self.startPos = None
        self.long_press_timer.stop()  # Stop the timer if the mouse is released

    # Quit the application on long press
    def close_application(self):
        QApplication.quit()
        

# Hovedvinduet
class MainWindow(QWidget):
    def __init__(self):
        super().__init__()

        # Set the window to fullscreen
        self.showFullScreen()

        # Create a layout to center the content
        outer_layout = QVBoxLayout()
        outer_layout.setContentsMargins(0, 0, 0, 0)  # Remove margins
        outer_layout.setSpacing(0)  # Remove spacing
        outer_layout.setAlignment(Qt.AlignCenter)  # Center the content

        # Create the main content layout
        main_layout = QVBoxLayout()
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Set the fixed size for the content
        self.body = ScrollableBordy()
        self.body.setFixedSize(800, 480)  # Keep the content size fixed

        # Add the content to the main layout
        main_layout.addWidget(self.body)

        # Add the main layout to the outer layout
        outer_layout.addLayout(main_layout)

        # Set the outer layout as the main layout
        self.setLayout(outer_layout)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.long_press_timer.start(2000)  # Start timer for 2 seconds

    def mouseReleaseEvent(self, event):
        self.long_press_timer.stop()  # Stop the timer if the mouse is released

# Main-funktion for at køre applikationen
def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(stylesheet)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
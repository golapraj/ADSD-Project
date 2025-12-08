![Project Screenshot](./outputs/index.png)
# GasTracker
GasTracker is a full-stack web application designed to help users monitor, track, and visualize fuel prices across various service stations. It features a real-time geospatial dashboard, detailed market statistics, and historical price trend analysis.

## Features
### Interactive Dashboard:
Live Map: Visualize gas stations on a Google Map with markers displaying current prices.
Market Overview: Auto-calculated statistics showing the lowest, highest, and average prices for the day across all fuel grades.
Price Trends: Dynamic 30-day line chart visualizing price fluctuations for Regular, Midgrade, Premium, and Diesel.

### Station Management:
Add, edit, and delete gas stations.
Interactive Coordinate Picker: Click on a map to automatically fill in station latitude and longitude during creation.

### Price Logging:
Log price entries for specific stations and fuel grades.
Support for 4 major fuel types: Regular (87), Midgrade (89), Premium (91), and Diesel.

### Responsive Design: Built with Tailwind CSS for a clean, mobile-friendly interface.

## Tech Stack
Backend: Python 3, Flask
Database: MongoDB (Atlas), PyMongo
Frontend: HTML5, Jinja2 Templates, JavaScript
Styling: Tailwind CSS (via CDN)

APIs & Libraries:
Google Maps JavaScript API (Mapping & Geocoding)
Chart.js (Data Visualization)

## Project Structure
```text
├── app.py                  # Main Flask application and API routes
├── templates/              # Jinja2 HTML templates
│   ├── base.html           # Master layout
│   ├── index.html          # Dashboard (Map + Stats + Charts)
│   ├── stations.html       # Station management list
│   ├── station_form.html   # Add/Edit station form
│   ├── prices.html         # Price log list
│   └── price_form.html     # Add/Edit price form
├── README.md
└── test_app.py
```text

## Installation & Setup
Clone the repository
cd gastracker
Install Dependencies
Ensure you have Python installed, then install the required packages:
pip install flask pymongo
Configure Database
Open app.py.
Update the MONGO_URI variable with your MongoDB connection string.
Replace the Google Maps API key in index.html and station_form.html with your own key.
Run the Application
python app.py


## Access the App
Open your browser and navigate to: http://127.0.0.1:5000

API Endpoints
The application exposes internal API endpoints for the frontend visualization:
GET /api/stations
Returns a JSON list of all stations, including their latest prices per grade and calculated "marker price" for the map.
GET /api/trends
Returns JSON data aggregating the last 30 days of price history, grouped by date and grade, formatted for Chart.js.



## License

This project is open-source and available under the MIT License.
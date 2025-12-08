import os
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, redirect, url_for
from pymongo import MongoClient
from bson.objectid import ObjectId

app = Flask(__name__)

# --- CONFIGURATION ---
MONGO_URI = os.getenv("MONGO_URI")
app.secret_key = "super_secret_key" 

try:
    client = MongoClient(MONGO_URI)
    db = client.gas_tracker_db
    stations_collection = db.stations
    prices_collection = db.prices
    print("Connected to MongoDB!")
except Exception as e:
    print(f"Error connecting to MongoDB: {e}")

# --- FILTERS ---
@app.template_filter('str')
def string_filter(value):
    return str(value) if value else ""

# --- PAGE ROUTES ---
@app.route('/')
def index():
    # Google Maps key
    maps_key = os.getenv("GOOGLE_MAPS_API_KEY")
    return render_template('index.html', google_maps_key=maps_key)

@app.route('/stations')
def list_stations():
    stations = list(stations_collection.find())
    return render_template('stations.html', stations=stations)

@app.route('/stations/add', methods=['GET', 'POST'])
def add_station():
    if request.method == 'POST':
        try:
            data = {
                "name": request.form.get('name'),
                "address": request.form.get('address'),
                "lat": float(request.form.get('lat')),
                "lng": float(request.form.get('lng'))
            }
            stations_collection.insert_one(data)
            return redirect(url_for('list_stations'))
        except Exception as e:
            return f"Error: {e}", 500
    return render_template('station_form.html', station=None)

@app.route('/stations/edit/<station_id>', methods=['GET', 'POST'])
def edit_station(station_id):
    if request.method == 'POST':
        try:
            update_data = {
                "name": request.form.get('name'),
                "address": request.form.get('address'),
                "lat": float(request.form.get('lat')),
                "lng": float(request.form.get('lng'))
            }
            stations_collection.update_one({"_id": ObjectId(station_id)}, {"$set": update_data})
            return redirect(url_for('list_stations'))
        except Exception as e:
            return f"Error: {e}", 500
    station = stations_collection.find_one({"_id": ObjectId(station_id)})
    return render_template('station_form.html', station=station)

@app.route('/stations/delete/<station_id>', methods=['POST'])
def delete_station_route(station_id):
    stations_collection.delete_one({"_id": ObjectId(station_id)})
    prices_collection.delete_many({"station_id": ObjectId(station_id)})
    return redirect(url_for('list_stations'))

@app.route('/prices')
def list_prices():
    prices = list(prices_collection.find().sort("timestamp", -1).limit(50))
    for p in prices:
        station = stations_collection.find_one({"_id": p['station_id']})
        p['station_name'] = station['name'] if station else "Unknown Station"
    return render_template('prices.html', prices=prices)

@app.route('/prices/add', methods=['GET', 'POST'])
def add_price():
    if request.method == 'POST':
        try:
            ts_str = request.form.get('timestamp')
            if len(ts_str) == 16: # YYYY-MM-DDTHH:MM
                timestamp = datetime.strptime(ts_str, '%Y-%m-%dT%H:%M')
            else:
                timestamp = datetime.strptime(ts_str, '%Y-%m-%dT%H:%M:%S')

            data = {
                "station_id": ObjectId(request.form.get('station_id')),
                "grade": request.form.get('grade'),
                "price": float(request.form.get('price')),
                "timestamp": timestamp
            }
            prices_collection.insert_one(data)
            return redirect(url_for('list_prices'))
        except Exception as e:
            print(f"Error adding price: {e}")
            return f"Error: {e}", 500

    stations = list(stations_collection.find())
    default_time = datetime.now().strftime('%Y-%m-%dT%H:%M')
    return render_template('price_form.html', price=None, stations=stations, default_time=default_time)

@app.route('/prices/edit/<price_id>', methods=['GET', 'POST'])
def edit_price(price_id):
    if request.method == 'POST':
        try:
            ts_str = request.form.get('timestamp')
            timestamp = datetime.strptime(ts_str, '%Y-%m-%dT%H:%M')
            
            update_data = {
                "station_id": ObjectId(request.form.get('station_id')),
                "grade": request.form.get('grade'),
                "price": float(request.form.get('price')),
                "timestamp": timestamp
            }
            prices_collection.update_one({"_id": ObjectId(price_id)}, {"$set": update_data})
            return redirect(url_for('list_prices'))
        except Exception as e:
            return f"Error: {e}", 500

    price_entry = prices_collection.find_one({"_id": ObjectId(price_id)})
    stations = list(stations_collection.find())
    return render_template('price_form.html', price=price_entry, stations=stations)

@app.route('/prices/delete/<price_id>', methods=['POST'])
def delete_price_route(price_id):
    prices_collection.delete_one({"_id": ObjectId(price_id)})
    return redirect(url_for('list_prices'))

# --- API ROUTES ---
@app.route('/api/stations', methods=['GET'])
def api_get_stations():
    stations = stations_collection.find()
    result = []
    # Define the grades to track
    target_grades = ['Regular (87)', 'Midgrade (89)', 'Premium (91)', 'Diesel']

    for station in stations:
        prices_dict = {}
        
        # Fetch latest price for EACH grade
        for grade in target_grades:
            latest_log = prices_collection.find_one(
                {'station_id': station['_id'], 'grade': grade},
                sort=[('timestamp', -1)]
            )
            if latest_log:
                prices_dict[grade] = latest_log['price']
        
        # Determine a "Display Price" for the map marker
        marker_price = prices_dict.get('Regular (87)', 0.0)
        if marker_price == 0.0 and prices_dict:
            marker_price = list(prices_dict.values())[0]

        result.append({
            'id': str(station['_id']),
            'name': station['name'],
            'address': station['address'],
            'lat': station['lat'],
            'lng': station['lng'],
            'prices': prices_dict,
            'marker_price': marker_price 
        })
    
    return jsonify(result)

@app.route('/api/trends', methods=['GET'])
def get_trends():
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=30)
    
    # Group by Date AND Grade
    pipeline = [
        {"$match": {"timestamp": {"$gte": start_date}}},
        {"$group": {
            "_id": {
                "date": {"$dateToString": {"format": "%Y-%m-%d", "date": "$timestamp"}},
                "grade": "$grade"
            },
            "avgPrice": {"$avg": "$price"}
        }},
        {"$sort": {"_id.date": 1}}
    ]
    
    results = list(prices_collection.aggregate(pipeline))
    
    # Process data for Chart.js
    if not results:
        return jsonify({'labels': [], 'datasets': {}})

    all_dates = sorted(list(set(r['_id']['date'] for r in results)))
    grades = ['Regular (87)', 'Midgrade (89)', 'Premium (91)', 'Diesel']
    
    # Initialize structure to handle missing days
    organized_data = { g: {date: None for date in all_dates} for g in grades }
    
    for r in results:
        g = r['_id']['grade']
        d = r['_id']['date']
        if g in organized_data:
            organized_data[g][d] = round(r['avgPrice'], 2)
            
    final_datasets = {}
    for g in grades:
        final_datasets[g] = [organized_data[g][d] for d in all_dates]
        
    return jsonify({'labels': all_dates, 'datasets': final_datasets})

if __name__ == '__main__':
    app.run(debug=True, port=5000, use_reloader=True)
import pytest
from app import app, stations_collection, prices_collection
from bson.objectid import ObjectId
import json
from datetime import datetime


@pytest.fixture
def client():
    app.config['TESTING'] = True
    
    with app.test_client() as client:
        yield client

# --- ROUTE TESTS ---
def test_index_route(client):
    """Test that the home page loads successfully."""
    response = client.get('/')
    assert response.status_code == 200
    assert b"GasTracker" in response.data

def test_stations_page_load(client):
    """Test that the stations list page loads."""
    response = client.get('/stations')
    assert response.status_code == 200
    assert b"Manage Stations" in response.data

# --- FUNCTIONAL TESTS (CRUD) ---
def test_add_station(client):
    """Test adding a new station via POST request."""
    station_data = {
        "name": "Test Station 1",
        "address": "123 Test Lane",
        "lat": "41.7128",
        "lng": "-81.0060"
    }
    
    # Send POST request
    response = client.post('/stations/add', data=station_data, follow_redirects=True)
    
    # Check if redirect happened (successful post usually redirects)
    assert response.status_code == 200
    
    # Verify data was actually saved in the REAL DB
    saved_station = stations_collection.find_one({"name": "Test Station 1"})
    assert saved_station is not None
    assert saved_station['address'] == "123 Test Lane"
    assert saved_station['lat'] == 41.7128
    
    #Clean up test data
    stations_collection.delete_one({"_id": saved_station['_id']})

def test_delete_station(client):
    """Test deleting a station."""
    #Insert a dummy station
    station_id = stations_collection.insert_one({
        "name": "To Delete",
        "address": "Nowhere",
        "lat": 0.0, 
        "lng": 0.0
    }).inserted_id
    
    #Send delete request
    response = client.post(f'/stations/delete/{str(station_id)}', follow_redirects=True)
    assert response.status_code == 200
    
    #Verify it's gone
    assert stations_collection.find_one({"_id": station_id}) is None

def test_add_price_log(client):
    """Test logging a price for a station."""
    # 1. Create a station first
    station_id = stations_collection.insert_one({
        "name": "Price Station",
        "address": "Price Ave"
    }).inserted_id
    
    #Prepare price data
    price_data = {
        "station_id": str(station_id),
        "grade": "Regular (87)",
        "price": "3.50",
        "timestamp": "2023-10-01T12:00" # Matches format expected by app.py
    }
    
    #Post data
    response = client.post('/prices/add', data=price_data, follow_redirects=True)
    assert response.status_code == 200
    
    #Verify in DB
    saved_price = prices_collection.find_one({"station_id": ObjectId(station_id)})
    assert saved_price is not None
    assert saved_price['price'] == 3.50
    assert isinstance(saved_price['timestamp'], datetime)
    
    #Clean up
    stations_collection.delete_one({"_id": station_id})
    prices_collection.delete_one({"_id": saved_price['_id']})

# --- API TESTS ---
def test_api_stations_json(client):
    """Test the map API endpoint returns correct JSON structure."""
    #Add a station and a price
    station_id = stations_collection.insert_one({
        "name": "API Station",
        "address": "API Blvd",
        "lat": 10.0,
        "lng": 20.0
    }).inserted_id
    
    price_id = prices_collection.insert_one({
        "station_id": station_id,
        "grade": "Regular (87)",
        "price": 4.00,
        "timestamp": datetime.now()
    }).inserted_id
    
    #Call API
    response = client.get('/api/stations')
    assert response.status_code == 200
    
    data = json.loads(response.data)
    #Find our specific test station in the results
    test_station = next((s for s in data if s['name'] == "API Station"), None)
    
    assert test_station is not None
    assert test_station['marker_price'] == 4.00
    assert "Regular (87)" in test_station['prices']
    
    #Clean up
    stations_collection.delete_one({"_id": station_id})
    prices_collection.delete_one({"_id": price_id})
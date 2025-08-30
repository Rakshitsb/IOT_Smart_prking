import time
import RPi.GPIO as GPIO
import os, sys
from urllib.parse import urlparse
import paho.mqtt.client as paho
import signal
import sys
import joblib
import pandas as pd
import keyboard

def signal_handler(sig, frame):
    print('\n[INFO] Script stopped by Ctrl+C')
    GPIO.cleanup()
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)

GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)

# Define GPIO pins for 4 sensors
slot1_Sensor = 17
slot2_Sensor = 18
slot3_Sensor = 27
slot4_Sensor = 22

GPIO.setup(slot1_Sensor, GPIO.IN) 
GPIO.setup(slot2_Sensor, GPIO.IN)
GPIO.setup(slot3_Sensor, GPIO.IN)
GPIO.setup(slot4_Sensor, GPIO.IN)

# Load ML model
model = joblib.load('parking_price_model.pkl')

            
            
# MQTT setup

def on_connect(self, mosq, obj, rc):
    self.subscribe("Fan", 0)  # example topic
    


def on_publish(mosq, obj, mid):
    print("mid: " + str(mid))

mqttc = paho.Client()
mqttc.on_connect = on_connect
mqttc.on_publish = on_publish

# Change the broker URL if needed (you can use Ventru's or EMQX as in this example)
url_str = os.environ.get('CLOUDMQTT_URL', 'tcp://broker.emqx.io:1883') 
url = urlparse(url_str)
mqttc.connect(url.hostname, url.port)

counter = 0

# Main loop
while True:
    rc = mqttc.loop()

    # Read sensors
    slot1_status = GPIO.input(slot1_Sensor)
    time.sleep(0.1)
    slot2_status = GPIO.input(slot2_Sensor)
    time.sleep(0.1)
    slot3_status = GPIO.input(slot3_Sensor)
    time.sleep(0.1)
    slot4_status = GPIO.input(slot4_Sensor)
    time.sleep(0.1)
    
    if counter % 6 == 0:
        change = input("Change day/hour? (y/n): ").lower()
        if change == 'y':
            try:
                day_of_week_from_app = int(input("Enter new day of week (0=Mon ... 6=Sun): "))
                hour_from_app = int(input("Enter new hour of the day (0-23): "))
            except ValueError:
                print("Invalid input. Please enter integers.")
    
    counter += 1
    # Calculate total occupied vehicles (1 = occupied)
    vehicle_count = 0
    vehicle_count += 1 if slot1_status == False else 0
    vehicle_count += 1 if slot2_status == False else 0
    vehicle_count += 1 if slot3_status == False else 0
    vehicle_count += 1 if slot4_status == False else 0
    
        # Use values sent from app
    day_of_week = day_of_week_from_app
    hour = hour_from_app

    # Determine peak features
    is_peak_day = 1 if day_of_week in [5, 6] else 0
    is_peak_hour = 1 if (8 <= hour <= 11 or 17 <= hour <= 21) else 0

    # Prepare input for ML model
    input_data = pd.DataFrame([{
        'day_of_week': day_of_week,
        'hour': hour,
        'vehicle_count': vehicle_count,
        'is_peak_day': is_peak_day,
        'is_peak_hour': is_peak_hour
    }])

    # Predict parking price
    predicted_price = model.predict(input_data)[0]

    # Publish each slot status
    mqttc.publish("slot1", "1" if slot1_status == False else "0")
    mqttc.publish("slot2", "1" if slot2_status == False else "0")
    mqttc.publish("slot3", "1" if slot3_status == False else "0")
    mqttc.publish("slot4", "1" if slot4_status == False else "0")
    mqttc.publish("peakday", "1" if  is_peak_day == 1 else "0")
    mqttc.publish("peaktime", "1" if  is_peak_hour == 1 else "0")
    mqttc.publish("price", f"{predicted_price:.2f}")

    print("Published statuses: ",
          f"Slot1={'1' if slot1_status == False else '0'}",
          f"Slot2={'1' if slot2_status == False else '0'}",
          f"Slot3={'1' if slot3_status == False else '0'}",
          f"Slot4={'1' if slot4_status == False else '0'}")
    print("-" * 50)
    print(f"Occupied Spots: {vehicle_count}")
    print(f"Day: {day_of_week} | Hour: {hour} | Peak Day: {is_peak_day} | Peak Hour: {is_peak_hour}")
    print(f"Predicted Parking Price: ?{predicted_price:.2f}")
    print("-" * 50)

    time.sleep(5)  # Adjust frequency of publishing


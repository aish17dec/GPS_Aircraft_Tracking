# json is used to serialize Python dictionaries into JSON strings.
# This is necessary when sending data to AWS Kinesis and in HTTP responses.
import json

# boto3 is the AWS SDK for Python.
# It allows this Lambda function to interact with AWS services—in this case, Amazon Kinesis.
import boto3

# requests is a third-party HTTP library used to send HTTP requests.
# Here, it is used to fetch real-time aircraft data from the OpenSky Network API.
import requests


# Name of the Kinesis Data Stream where aircraft state data will be published
KINESIS_STREAM = 'OpenSkyGPSStream'

# Initialize the Kinesis client using Boto3
# This client is used to push records into the Kinesis stream
eventbridge = boto3.client("events")

# Main Lambda handler function
# This function is triggered manually, on a schedule, or via another AWS service
def lambda_handler(event, context):
    try:
        # Make a GET request to the OpenSky Network REST API
        # This API returns live state vectors for all tracked aircraft
        response = requests.get("https://opensky-network.org/api/states/all", timeout=10)
        response.raise_for_status()  # Raise an HTTPError for bad responses (4xx or 5xx)

        # Parse the JSON response body
        data = response.json()

        # The "states" field is a list of aircraft data arrays
        # Each array contains multiple data points about a single aircraft
        states = data.get("states", [])
        events_list = []
        total_record_published = 0


        # Process only the first 50 aircraft records to avoid overwhelming Kinesis
        for state in states[:100]:
            payload = {
                "Source": "opensky.aircraft.tracking",
                "DetailType": "AircraftStateUpdate",
                "Detail": json.dumps({
                    "icao24": state[0],
                    "callsign": state[1],
                    "origin_country": state[2],
                    "time_position": state[3],
                    "last_contact": state[4],
                    "longitude": state[5],
                    "latitude": state[6],
                    "baro_altitude": state[7],
                    "on_ground": state[8],
                    "velocity": state[9],
                    "heading": state[10],
                    "vertical_rate": state[11]
                }),
                "EventBusName": "default"
            }
            events_list.append(payload)

        # If batch reaches 10, send and reset the list
            if len(events_list) == 10:
                total_record_published += len(events_list)
                eventbridge.put_events(Entries=events_list)
                events_list = []  # Reset list for next batch

        # Send remaining events if they are less than 10
        if events_list:
            total_record_published += len(events_list)
            eventbridge.put_events(Entries=events_list)


        # Return a success response with the number of records sent
        return {
            'statusCode': 200,
            'body': f"Published {total_record_published} records to Event bridge."
        }

    # Handle HTTP-related exceptions (network issues, timeouts, 4xx, 5xx)
    except requests.exceptions.RequestException as e:
        return {
            'statusCode': 500,
            'body': f"Request error: {str(e)}"
        }

    # Handle any other unexpected exception (e.g., boto3 errors, JSON parsing issues)
    except Exception as e:
        return {
            'statusCode': 500,
            'body': f"Unexpected error: {str(e)}"
        }

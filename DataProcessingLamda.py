# base64 is used to decode the Kinesis stream payloads, which are Base64-encoded
import base64

# json is used to parse the decoded payloads and log structured output
import json

# boto3 is the AWS SDK for Python — it's used here to write data into DynamoDB
import boto3

# logging is used for structured and centralized log output to CloudWatch
import logging

# os is used to read environment variables, allowing flexible configuration
import os

# decimal is used because DynamoDB requires numbers to be stored as Decimal objects (not float)
from decimal import Decimal

# botocore exceptions used to catch AWS service-level and connection-related errors
from botocore.exceptions import ClientError, EndpointConnectionError


# ---------- Setup & Configuration ----------

# Set up structured logging — INFO level ensures most important events are logged
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Get the DynamoDB table name from an environment variable, with a fallback default
TABLE_NAME = os.getenv('DYNAMODB_TABLE', 'AircraftLiveState')

# Initialize DynamoDB resource and reference the configured table
dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(TABLE_NAME)

# ---------- Helper Function: Payload Parser ----------

# This function decodes the Base64-encoded Kinesis record,
# parses the JSON payload, and converts numerical values to Decimal
# (required by DynamoDB for accurate precision handling)
def parse_payload(data):

    # Convert float fields to Decimal for DynamoDB compatibility
    for key in ['longitude', 'latitude', 'baro_altitude', 'velocity', 'heading', 'vertical_rate']:
        if key in data and data[key] is not None:
            data[key] = Decimal(str(data[key]))  # Convert to string first to preserve precision

    # Ensure timestamps are stored as integers
    data['last_contact'] = int(data.get('last_contact', 0))
    data['time_position'] = int(data.get('time_position') or 0)

    return data


# ---------- Main Lambda Handler ----------

# This Lambda function is triggered by a Kinesis Data Stream.
# It parses each record and writes structured aircraft state data to DynamoDB.
def lambda_handler(event, context):
    processed, failed = 0, 0  # Track success/failure counts

    # Process each record in the Kinesis event batch
    try:
        # Decode and parse the payload
        data = event["detail"]
        data = parse_payload(data)

        # Log a structured event for observability/debugging
        logger.info(json.dumps({
            "action": "parsed_record",
            "icao24": data["icao24"],
            "callsign": data["callsign"],
            "origin_country": data["origin_country"]
        }))

        # Store the parsed data into DynamoDB
        table.put_item(Item={
            'icao24': data['icao24'],
            'last_contact': str(data['last_contact']),  # Use string to allow as sort key if needed
            'callsign': data['callsign'],
            'origin_country': data['origin_country'],
            'time_position': data['time_position'],
            'longitude': data['longitude'],
            'latitude': data['latitude'],
            'baro_altitude': data['baro_altitude'],
            'on_ground': data['on_ground'],
            'velocity': data['velocity'],
            'heading': data['heading'],
            'vertical_rate': data['vertical_rate']
        })

        processed += 1  # Increment success count

    except (ValueError, KeyError) as e:
        # Handle cases where the data is malformed or missing required fields
        logger.warning(f"Skipping malformed record: {e}")
        failed += 1

    except (ClientError, EndpointConnectionError) as dynamo_err:
        # Catch AWS-specific errors like throttling, connection issues, or misconfiguration
        logger.error(f"DynamoDB error: {dynamo_err}")
        failed += 1

    except Exception as ex:
        # Catch any other unforeseen issues to prevent the Lambda from failing completely
        logger.exception(f"Unexpected failure: {ex}")
        failed += 1


    # Return an HTTP-style response summarizing the outcome
    return {
        "statusCode": 200,
        "recordsProcessed": processed,
        "recordsFailed": failed
    }

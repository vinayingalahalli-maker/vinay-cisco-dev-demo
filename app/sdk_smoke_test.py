"""Exercise the running service with the generated Python SDK.

Install the SDK first:
    pip install "postman/sdks/Collections SDKs/Vehicle Service Collection/python"
Then:
    export VEHICLE_API_KEY="<same secret the server uses>"
    python app/sdk_smoke_test.py
"""
import os

from vehicle_service_collection_sdk import VehicleServiceCollectionSdk

BASE_URL = os.environ.get("BASE_URL", "http://localhost:5000")

sdk = VehicleServiceCollectionSdk(
    api_key=os.environ["VEHICLE_API_KEY"], base_url=BASE_URL, timeout=10
)
svc = sdk.vehicle_service_collection_sdk

print("GET all:", svc.get_all_vehicles())

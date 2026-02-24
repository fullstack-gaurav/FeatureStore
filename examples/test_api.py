import requests
import json

BASE_URL = "http://localhost:8000"


def test_health_check():
    print("Testing health check...")
    response = requests.get(f"{BASE_URL}/api/v1/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}\n")


def test_get_customer_features(customer_id: str):    
    print(f"Testing get customer features for {customer_id}...")
    response = requests.get(f"{BASE_URL}/api/v1/customers/{customer_id}/features")
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        print(f"Response: {json.dumps(response.json(), indent=2)}\n")
    else:
        print(f"Error: {response.text}\n")


def test_ingest_from_api(customer_id: str):
    print(f"Testing API ingestion for {customer_id}...")
    response = requests.post(f"{BASE_URL}/api/v1/ingest/api/{customer_id}")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}\n")


def test_ingest_from_excel(file_path: str, customer_id_column: str = "customer_id"):
    print(f"Testing Excel ingestion from {file_path}...")
    with open(file_path, 'rb') as f:
        files = {'file': f}
        data = {'customer_id_column': customer_id_column}
        response = requests.post(
            f"{BASE_URL}/api/v1/ingest/excel",
            files=files,
            data=data
        )
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}\n")


if __name__ == "__main__":
    print("=" * 50)
    print("Feature Store API Test Script")
    print("=" * 50)
    print()
    
    # Test health check
    try:
        test_health_check()
    except Exception as e:
        print(f"Error: {e}\n")
        print("Make sure the API server is running!")
        exit(1)
    
    # Test getting features (will fail if no data exists)
    test_get_customer_features("CUST001")
    
    # Uncomment to test API ingestion (requires configured external API)
    # test_ingest_from_api("CUST001")
    
    # Uncomment to test Excel ingestion (requires Excel file)
    # test_ingest_from_excel("sample_data.xlsx")
    
    print("=" * 50)
    print("Tests completed!")
    print("=" * 50)


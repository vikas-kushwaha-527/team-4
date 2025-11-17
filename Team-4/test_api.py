"""
Simple test script to verify API functionality
Run this to test the API: python test_api.py
"""
import requests
import json

BASE_URL = "http://localhost:8000"

def test_login():
    """Test login functionality"""
    print("Testing login...")
    
    login_data = {
        "username": "user",
        "password": "user123"
    }
    
    response = requests.post(f"{BASE_URL}/api/auth/login", json=login_data)
    print(f"Login response: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        token = data.get("access_token")
        print(f"Login successful! Token: {token[:20]}...")
        return token
    else:
        print(f"Login failed: {response.text}")
        return None

def test_get_tickets(token):
    """Test getting tickets"""
    print("\nTesting get tickets...")
    
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{BASE_URL}/api/tickets/", headers=headers)
    
    print(f"Get tickets response: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        tickets = data.get("tickets", [])
        print(f"Found {len(tickets)} tickets")
        
        if tickets:
            first_ticket = tickets[0]
            print(f"First ticket ID: {first_ticket['id']}")
            return first_ticket['id']
    else:
        print(f"Get tickets failed: {response.text}")
    
    return None

def test_get_ticket_detail(token, ticket_id):
    """Test getting ticket detail"""
    print(f"\nTesting get ticket detail for ID {ticket_id}...")
    
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{BASE_URL}/api/tickets/{ticket_id}", headers=headers)
    
    print(f"Get ticket detail response: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Ticket title: {data.get('title')}")
        print("Ticket detail test successful!")
    else:
        print(f"Get ticket detail failed: {response.text}")

def main():
    print("Starting API tests...")
    
    # Test login
    token = test_login()
    if not token:
        print("Cannot continue without valid token")
        return
    
    # Test get tickets
    ticket_id = test_get_tickets(token)
    if not ticket_id:
        print("No tickets found to test detail")
        return
    
    # Test get ticket detail
    test_get_ticket_detail(token, ticket_id)
    
    print("\nAPI tests completed!")

if __name__ == "__main__":
    main()
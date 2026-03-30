import requests

BASE_URL = "http://sentiment-app-alb-1072602151.us-east-1.elb.amazonaws.com"

def test_main():
    response = requests.get(f"{BASE_URL}/")
    print(f"Answer: {response.json()}")

def test_health():
    response = requests.get(f"{BASE_URL}/health")
    print(f"Answer: {response.json()}")

def test_predict(text):
    payload = {"text": text}
    response = requests.post(f"{BASE_URL}/predict", json=payload)
    print(f"Text: {text}")
    print(f"Answer: {response.json()}")

if __name__ == "__main__":
    test_main()
    test_health()
    test_predict("Ale suuuper. Ale fajne. It's very cool!!!")
    test_predict("Ale kiepskie nie działa. It doesn't work!!!")
    test_predict("Cat is blue")
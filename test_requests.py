"""
Quick manual test script for the two required demo cases.
Run the server first: uvicorn main:app --reload
Then run: python test_requests.py
"""
import json
import requests

BASE_URL = "http://localhost:8000"

TEST_CASES = [
    {
        "name": "Standard request",
        "request": "Create a project plan for launching a mobile app in Q3.",
    },
    {
        "name": "Complex / ambiguous request",
        "request": (
            "We need some kind of report for the client meeting, not sure what "
            "exactly, they're upset about delays and budget, make it look good."
        ),
    },
]

for case in TEST_CASES:
    print("\n" + "=" * 70)
    print(f"TEST CASE: {case['name']}")
    print("=" * 70)

    response = requests.post(f"{BASE_URL}/agent", json={"request": case["request"]})

    if response.status_code != 200:
        print(f"FAILED [{response.status_code}]: {response.text}")
        continue

    data = response.json()
    print(f"\nDocument type: {data['document_type']}")
    print(f"\nPlan ({len(data['plan'])} steps):")
    for step in data["plan"]:
        print(f"  {step['step']}. {step['task']} — {step['purpose']}")

    print(f"\nReflection notes ({len(data['reflection_notes'])} issue(s) found & fixed):")
    for note in data["reflection_notes"]:
        print(f"  - [{note['section']}] {note['issue']}")

    print(f"\nSummary: {data['summary']}")
    print(f"Generated file: {data['docx_path']}")
    print(f"Download at: {BASE_URL}/agent/download/{data['docx_path'].split('/')[-1]}")

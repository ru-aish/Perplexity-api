#!/usr/bin/env python3
"""
Quick test script for the VNC-Perplexity API Server
Tests OpenAI and Anthropic compatible endpoints
"""

import requests
import json
import time

BASE_URL = "http://localhost:8000"

def test_health():
    """Test health endpoint"""
    print("🔍 Testing health endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        print(f"✅ Health Status: {response.status_code}")
        print(f"📊 Response: {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return False

def test_openai_chat():
    """Test OpenAI chat completions endpoint"""
    print("\n🤖 Testing OpenAI chat completions...")
    try:
        data = {
            "model": "perplexity-pro",
            "messages": [
                {"role": "user", "content": "What is the capital of France?"}
            ],
            "temperature": 0.7,
            "max_tokens": 100
        }
        
        response = requests.post(
            f"{BASE_URL}/v1/chat/completions",
            json=data,
            timeout=30
        )
        
        print(f"✅ OpenAI Status: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"📝 Response: {result['choices'][0]['message']['content'][:100]}...")
        else:
            print(f"❌ Error: {response.text}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ OpenAI test failed: {e}")
        return False

def test_anthropic_messages():
    """Test Anthropic messages endpoint"""
    print("\n🎭 Testing Anthropic messages...")
    try:
        data = {
            "model": "claude-3-sonnet",
            "max_tokens": 100,
            "messages": [
                {"role": "user", "content": "Explain quantum computing briefly"}
            ]
        }
        
        response = requests.post(
            f"{BASE_URL}/v1/messages",
            json=data,
            timeout=30
        )
        
        print(f"✅ Anthropic Status: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"📝 Response: {result['content'][0]['text'][:100]}...")
        else:
            print(f"❌ Error: {response.text}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Anthropic test failed: {e}")
        return False

def test_models():
    """Test models endpoint"""
    print("\n📋 Testing models endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/v1/models", timeout=5)
        print(f"✅ Models Status: {response.status_code}")
        if response.status_code == 200:
            models = response.json()
            print(f"📋 Available models: {len(models.get('data', []))} models")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Models test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 VNC-Perplexity API Server Test Suite")
    print("=" * 50)
    
    tests = [
        ("Health Check", test_health),
        ("Models Endpoint", test_models),
        ("OpenAI Chat", test_openai_chat),
        ("Anthropic Messages", test_anthropic_messages),
    ]
    
    results = []
    for name, test_func in tests:
        success = test_func()
        results.append((name, success))
        time.sleep(1)  # Brief pause between tests
    
    print("\n🎯 Test Results Summary")
    print("=" * 30)
    for name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{name:<20} {status}")
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    print(f"\n📊 Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Server is working correctly.")
    else:
        print("⚠️  Some tests failed. Check server logs for details.")

if __name__ == "__main__":
    main()
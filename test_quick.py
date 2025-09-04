#!/usr/bin/env python3
"""
Quick test script for VNC-Perplexity API Server
"""
import asyncio
import json
import time
from typing import Dict, Any

import httpx


async def test_server(base_url: str = "http://localhost:8000"):
    """Test server endpoints"""
    
    print("🧪 Testing VNC-Perplexity API Server")
    print("=" * 40)
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        
        # Test health endpoint
        try:
            print("📊 Testing health endpoint...")
            response = await client.get(f"{base_url}/health")
            print(f"✅ Health: {response.status_code} - {response.json()}")
        except Exception as e:
            print(f"❌ Health test failed: {e}")
            return
        
        # Test models endpoint
        try:
            print("\n📋 Testing models endpoint...")
            response = await client.get(f"{base_url}/v1/models")
            models_data = response.json()
            print(f"✅ Models: {response.status_code}")
            print(f"   Available models: {[m['id'] for m in models_data.get('data', [])]}")
        except Exception as e:
            print(f"❌ Models test failed: {e}")
        
        # Test status endpoint
        try:
            print("\n🔍 Testing status endpoint...")
            response = await client.get(f"{base_url}/status")
            status_data = response.json()
            print(f"✅ Status: {response.status_code}")
            print(f"   VNC running: {status_data.get('vnc', {}).get('vnc_running', False)}")
            print(f"   Active workers: {status_data.get('vnc', {}).get('active_workers', 0)}")
        except Exception as e:
            print(f"❌ Status test failed: {e}")
        
        # Test OpenAI endpoint with simple question
        try:
            print("\n🤖 Testing OpenAI chat endpoint...")
            openai_request = {
                "model": "perplexity-pro",
                "messages": [
                    {"role": "user", "content": "What is the capital of India?"}
                ],
                "max_tokens": 150,
                "temperature": 0.7
            }
            
            print(f"   Question: {openai_request['messages'][0]['content']}")
            response = await client.post(
                f"{base_url}/v1/chat/completions",
                json=openai_request,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                data = response.json()
                answer = data.get('choices', [{}])[0].get('message', {}).get('content', 'No answer')
                print(f"✅ OpenAI API: {response.status_code}")
                print(f"   Answer: {answer[:100]}{'...' if len(answer) > 100 else ''}")
            else:
                print(f"❌ OpenAI API failed: {response.status_code} - {response.text}")
                
        except Exception as e:
            print(f"❌ OpenAI test failed: {e}")
        
        # Test Anthropic endpoint with same question  
        try:
            print("\n🤖 Testing Anthropic messages endpoint...")
            anthropic_request = {
                "model": "perplexity-pro",
                "max_tokens": 150,
                "messages": [
                    {"role": "user", "content": "What is the capital of India?"}
                ]
            }
            
            print(f"   Question: {anthropic_request['messages'][0]['content']}")
            response = await client.post(
                f"{base_url}/v1/messages",
                json=anthropic_request,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                data = response.json()
                content = data.get('content', [{}])
                answer = content[0].get('text', 'No answer') if content else 'No answer'
                print(f"✅ Anthropic API: {response.status_code}")
                print(f"   Answer: {answer[:100]}{'...' if len(answer) > 100 else ''}")
            else:
                print(f"❌ Anthropic API failed: {response.status_code} - {response.text}")
                
        except Exception as e:
            print(f"❌ Anthropic test failed: {e}")


if __name__ == "__main__":
    print("🚀 Starting quick test...")
    asyncio.run(test_server())
    print("\n🏁 Test completed!")
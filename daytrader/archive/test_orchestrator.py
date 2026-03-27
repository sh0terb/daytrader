#!/usr/bin/env python3
"""Simple test for the AI Orchestrator."""

import sys
sys.path.insert(0, 'src')

from ai_orchestrator import AIOrchestrator

def test_orchestrator():
    print("Testing AI Orchestrator...")
    
    # Create orchestrator instance
    orchestrator = AIOrchestrator()
    
    # Test model availability
    available = orchestrator.list_available_models()
    print(f"Available models: {available}")
    
    # Test simple query
    print("\nTesting simple query...")
    response = orchestrator.query("What is 2+2?")
    print(f"Response: {response}")
    
    print("\nTest complete!")

if __name__ == "__main__":
    test_orchestrator()
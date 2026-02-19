import os
import boto3
import threading
from botocore.session import get_session
import json
import re

# AI Model Configuration (if using Google's Gemini or similar)
try:
    model = boto3.client("bedrock-runtime", region_name="us-east-1")
    model_id = "us.anthropic.claude-sonnet-4-20250514-v1:0"
    inference_arn = "arn:aws:bedrock:ap-south-1:820242936851:inference-profile/"
    bedrock_runtime = boto3.client(
                service_name="bedrock-runtime",
                region_name="us-east-1"
            )
    print("✅ AI model configured successfully")
    
except ImportError:
    print("⚠️ Google Generative AI not installed. Install with: pip install google-generativeai")
    model = None
except Exception as e:
    print(f"⚠️ AI model configuration failed: {e}")
    model = None

def load_model(prompt):
    native_request = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 10000,
            "temperature": 0.0,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt}
                        
                    ],
                }
            ],
        }
    response = model.invoke_model_with_response_stream(modelId=model_id, body=json.dumps(native_request))
    stream = response.get('body')
    if stream:
        print("Streaming response:")
        full_response = ""
        for event in stream:
            chunk = event.get('chunk')
            if chunk:
                # Decode the chunk
                chunk_obj = json.loads(chunk.get('bytes').decode())
                # Handle different types of chunks
                if chunk_obj['type'] == 'message_start':
                    print("Message started...")
                elif chunk_obj['type'] == 'content_block_start':
                    print("Content block started...")
                elif chunk_obj['type'] == 'content_block_delta':
                    # This contains the actual text content
                    if 'delta' in chunk_obj:
                        text = chunk_obj['delta'].get('text', '')
                        if text:
                            print(text, end='', flush=True)
                            full_response += text
                elif chunk_obj['type'] == 'content_block_stop':
                    print("\nContent block completed.")
                elif chunk_obj['type'] == 'message_delta':
                    # Contains usage information
                    if 'usage' in chunk_obj:
                        usage = chunk_obj['usage']
                        print(f"\nTokens used - Input: {usage.get('input_tokens', 0)}, Output: {usage.get('output_tokens', 0)}")
                elif chunk_obj['type'] == 'message_stop':
                    print("Message completed.")
    clean_output = re.sub(r"```json|```", "", full_response, flags=re.IGNORECASE).strip()
    clean_output = re.sub(r",\s*([}\]])", r"\1", clean_output)
    return clean_output
import os
# pyrefly: ignore [missing-import]
from dotenv import load_dotenv
# pyrefly: ignore [missing-import]
from huggingface_hub import InferenceClient

# Load env
env_path = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(env_path)
hf_token = os.getenv("HUGGINGFACEHUB_API_TOKEN")

if not hf_token:
    print("No token.")
    exit(1)

print("--- Testing Chat Completion (Conversational Task) ---")

model = "Qwen/Qwen2.5-72B-Instruct"
client = InferenceClient(token=hf_token)

print(f"\nTesting {model} with chat_completion...")
try:
    messages = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "What is the capital of France?"}
    ]
    
    response = client.chat_completion(
        messages=messages,
        model=model, 
        max_tokens=100
    )
    
    print(f"✅ SUCCESS!")
    # Accessing response content safely
    print(f"Response: {response.choices[0].message.content}")

except Exception as e:
    print(f"❌ FAILED. Error: {e}")

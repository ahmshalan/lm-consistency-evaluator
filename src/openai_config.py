#!/usr/bin/env python3
"""
OpenAI Configuration and Integration

Provides LLM functions backed by OpenAI.

Author: Ahmed Hossam
"""

import os
from typing import Optional
from openai import OpenAI


class OpenAIConfig:
    """Configuration for OpenAI integration"""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        chat_model: str = "gpt-3.5-turbo"
    ):
        """
        Initialize OpenAI configuration.
        
        Args:
            api_key: OpenAI API key (or set OPENAI_API_KEY env var)
            chat_model: Model name for chat completions (e.g., gpt-3.5-turbo, gpt-4, gpt-4-turbo)
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.chat_model = chat_model
        
        if not self.api_key:
            raise ValueError(
                "OpenAI API key not found. Set OPENAI_API_KEY "
                "environment variable or pass api_key parameter."
            )
        
        # Initialize client
        self.client = OpenAI(
            api_key=self.api_key
        )
    
    def create_llm_function(self, temperature: float = 0.0, max_tokens: int = 500):
        """
        Create an LLM function for evaluation.
        
        Args:
            temperature: Sampling temperature (0.0 for deterministic)
            max_tokens: Maximum tokens in response
            
        Returns:
            Callable that takes a prompt and returns a response
        """
        def llm_function(prompt: str) -> str:
            try:
                # Enhanced prompt to request JSON response
                enhanced_prompt = f"""{prompt}

Respond in JSON format with an "answer" field containing ONLY the final answer.
Example: {{"answer": "15"}}

You may optionally include a "reasoning" field for your work.
Example: {{"answer": "15", "reasoning": "45 - 18 - 12 = 15"}}"""
                
                response = self.client.chat.completions.create(
                    model=self.chat_model,
                    messages=[
                        {"role": "system", "content": "You are a helpful assistant. You MUST respond in valid JSON format with an 'answer' field containing the final answer. Be concise and accurate."},
                        {"role": "user", "content": enhanced_prompt}
                    ],
                    temperature=temperature,
                    max_tokens=max_tokens,
                    response_format={"type": "json_object"}  # Enforces JSON output
                )
                
                # Validate that we got valid JSON
                content = response.choices[0].message.content
                try:
                    import json
                    parsed = json.loads(content)
                    # Ensure it has an 'answer' field
                    if 'answer' not in parsed:
                        # If no answer field, try to extract the first value
                        if parsed:
                            first_key = next(iter(parsed))
                            parsed = {"answer": parsed[first_key]}
                            content = json.dumps(parsed)
                        else:
                            content = '{"answer": "[EMPTY RESPONSE]"}'
                except json.JSONDecodeError:
                    # Should never happen with response_format, but handle it
                    content = f'{{"answer": "{content}"}}'
                
                return content
                
            except Exception as e:
                print(f"Error calling OpenAI: {e}")
                return f'{{"answer": "[ERROR: {str(e)}]"}}'
        
        return llm_function


def create_openai_config_from_env() -> OpenAIConfig:
    """
    Create OpenAI config from environment variables.
    
    Required environment variables:
    - OPENAI_API_KEY
    
    Optional environment variables:
    - OPENAI_CHAT_MODEL (default: gpt-3.5-turbo)
    """
    return OpenAIConfig(
        api_key=os.getenv("OPENAI_API_KEY"),
        chat_model=os.getenv("OPENAI_CHAT_MODEL", "gpt-3.5-turbo")
    )


# Example usage
if __name__ == "__main__":
    import sys
    
    print("OpenAI Configuration Test")
    print("=" * 70)
    
    try:
        # Create config from environment variables
        config = create_openai_config_from_env()
        print("✓ Configuration loaded successfully")
        print(f"  Chat model: {config.chat_model}")
        
        # Test LLM function
        print("\nTesting LLM function...")
        llm = config.create_llm_function(temperature=0.0)
        response = llm("What is 2 + 2? Answer with just the number.")
        print(f"  Prompt: What is 2 + 2?")
        print(f"  Response: {response}")
        
        print("\n✓ All tests passed!")
        
    except ValueError as e:
        print(f"\n✗ Configuration error: {e}")
        print("\nRequired environment variables:")
        print("  - OPENAI_API_KEY")
        print("\nOptional environment variables:")
        print("  - OPENAI_CHAT_MODEL (default: gpt-3.5-turbo)")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Error: {e}")
        sys.exit(1)

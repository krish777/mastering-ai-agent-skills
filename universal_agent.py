import os
import re
from pathlib import Path
from litellm import completion
from dotenv import load_dotenv

load_dotenv()

# ==========================================
# UNIVERSAL MODEL CONFIGURATION
# ==========================================
# You can swap these by just changing the string!
# Claude:  "claude-3-5-sonnet-20241022"
# GPT-4o:  "gpt-4o"
# Gemini:  "gemini/gemini-1.5-pro"
# Llama 3: "ollama/llama3"
# ==========================================
# MODEL = "claude-sonnet-4-5" 
MODEL = "gpt-4o" 

BASE_DIR = Path(__file__).parent
SKILLS_DIR = BASE_DIR / "custom_skills"

def parse_skill_metadata(skill_path: Path):
    """Simple parser for SKILL.md frontmatter."""
    skill_file = skill_path / "SKILL.md"
    if not skill_file.exists():
        return None
    
    content = skill_file.read_text()
    match = re.search(r'^---\s*\n(.*?)\n---', content, re.DOTALL | re.MULTILINE)
    if not match:
        return None
    
    yaml_text = match.group(1)
    metadata = {}
    for line in yaml_text.split('\n'):
        if ':' in line:
            key, val = line.split(':', 1)
            metadata[key.strip()] = val.strip()
    
    return {
        "name": metadata.get("name"),
        "description": metadata.get("description"),
        "path": str(skill_path)
    }

def get_skills_discovery_prompt():
    """Generates the <available_skills> block."""
    skills = []
    for skill_folder in SKILLS_DIR.iterdir():
        if skill_folder.is_dir():
            meta = parse_skill_metadata(skill_folder)
            if meta:
                skills.append(meta)
    
    prompt = "<available_skills>\n"
    for s in skills:
        prompt += f"  <skill>\n"
        prompt += f"    <name>{s['name']}</name>\n"
        prompt += f"    <description>{s['description']}</description>\n"
        prompt += f"  </skill>\n"
    prompt += "</available_skills>"
    return prompt

def run_agent_universal(user_query):
    system_prompt = (
        "You are an AI assistant equipped with skills. "
        "Review the available skills below. If a user's request matches a skill, "
        "mention that you are loading it and then answer using the skill's expertise.\n\n"
        f"{get_skills_discovery_prompt()}"
    )

    print(f"\n--- [USING MODEL]: {MODEL} ---")
    print(f"--- USER QUERY ---\n{user_query}\n")

    # Turn 1: Discovery using litellm.completion
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_query}
    ]
    
    response = completion(
        model=MODEL,
        messages=messages
    )
    
    discovery_response = response.choices[0].message.content
    print(f"--- RESPONSE (Discovery) ---\n{discovery_response}\n")
    
    # If the model mentions a skill name, load the full text
    if "unit-converter" in discovery_response.lower():
        print("--- [ACTION]: LOADING FULL SKILL ---\n")
        full_instructions = (SKILLS_DIR / "unit-converter" / "SKILL.md").read_text()
        
        messages.append({"role": "assistant", "content": discovery_response})
        messages.append({
            "role": "user", 
            "content": f"Full instructions for 'unit-converter' loaded:\n\n{full_instructions}\n\nPlease proceed."
        })
        
        final_response = completion(
            model=MODEL,
            messages=messages
        )
        print(f"--- RESPONSE (Execution) ---\n{final_response.choices[0].message.content}")

if __name__ == "__main__":
    run_agent_universal("Convert 10 furlongs to smoots please.")

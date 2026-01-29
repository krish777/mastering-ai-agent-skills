import os
import re
from pathlib import Path
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

# Configuration
BASE_DIR = Path(__file__).parent
SKILLS_DIR = BASE_DIR / "custom_skills"
MODEL = "claude-sonnet-4-5"

client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

def parse_skill_metadata(skill_path: Path):
    """Simple parser for SKILL.md frontmatter."""
    skill_file = skill_path / "SKILL.md"
    if not skill_file.exists():
        return None
    
    content = skill_file.read_text()
    # Extract YAML frontmatter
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

def run_agent(user_query):
    system_prompt = (
        "You are an AI assistant equipped with skills. "
        "Review the available skills below. If a user's request matches a skill, "
        "mention that you are loading it and then answer using the skill's expertise.\n\n"
        f"{get_skills_discovery_prompt()}"
    )

    print(f"--- DISCOVERY PROMPT ---\n{system_prompt}\n")
    print(f"--- USER QUERY ---\n{user_query}\n")

    # Turn 1: Discovery
    messages = [{"role": "user", "content": user_query}]
    response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=system_prompt,
        messages=messages
    )
    
    print(f"--- CLAUDE RESPONSE (Discovery) ---\n{response.content[0].text}\n")
    
    # If Claude mentions unit-converter, we load the full instructions
    if "unit-converter" in response.content[0].text.lower():
        print("--- LOADING FULL SKILL ---\n")
        full_instructions = (SKILLS_DIR / "unit-converter" / "SKILL.md").read_text()
        
        # Turn 2: Execution (Injecting full instructions)
        messages.append({"role": "assistant", "content": response.content[0].text})
        messages.append({
            "role": "user", 
            "content": f"I have loaded the full instructions for 'unit-converter' below. Please proceed with the task.\n\n{full_instructions}"
        })
        
        final_response = client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=system_prompt,
            messages=messages
        )
        print(f"--- CLAUDE RESPONSE (Execution) ---\n{final_response.content[0].text}")

if __name__ == "__main__":
    run_agent("How many smoots are in 50 furlongs?")

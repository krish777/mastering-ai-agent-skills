import os
from pathlib import Path
from anthropic import Anthropic
from anthropic.lib import files_from_dir
from dotenv import load_dotenv

# 1. Setup & Auth
# Make sure you have ANTHROPIC_API_KEY in a .env file
load_dotenv()

client = Anthropic(
    api_key=os.environ.get("ANTHROPIC_API_KEY"),
    # Skills require this specific beta header
    default_headers={"anthropic-beta": "skills-2025-10-02"}
)

def get_or_create_skill(skill_dir_path, display_title):
    """Checks if a skill exists with the given title; if not, uploads it."""
    print(f"Checking for existing skill: '{display_title}'...")
    
    # List existing custom skills
    existing_skills = client.beta.skills.list(source="custom")
    
    for skill in existing_skills.data:
        if skill.display_title == display_title:
            print(f"✓ Found existing Skill! Reusing ID: {skill.id}")
            return skill

    print(f"No existing skill found. Uploading from {skill_dir_path}...")
    skill = client.beta.skills.create(
        display_title=display_title,
        files=files_from_dir(skill_dir_path)
    )
    print(f"✓ New Skill Created! ID: {skill.id}")
    return skill

def test_skill(skill_id, prompt):
    """Runs a message and handles tool use loops to get a final answer."""
    print(f"\n[Prompt]: {prompt}")
    
    # Initialize message list
    messages = [{"role": "user", "content": prompt}]
    
    while True:
        response = client.beta.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=4096,
            container={
                "skills": [{"type": "custom", "skill_id": skill_id, "version": "latest"}]
            },
            tools=[{"type": "code_execution_20250825", "name": "code_execution"}],
            messages=messages,
            betas=["code-execution-2025-08-25", "skills-2025-10-02"]
        )

        # Add Claude's response to the conversation history
        messages.append({"role": "assistant", "content": response.content})

        # Process the content blocks
        has_tool_use = False
        for block in response.content:
            if block.type == "text":
                print(f"\n[Claude]: {block.text}")
            elif block.type == "tool_use":
                has_tool_use = True
                print(f"\n[Action]: Running skill script...")
                # Note: In the Skills Beta, the 'code_execution' tool 
                # is handled by the Anthropic environment. The result
                # will be provided in the next turn if we were in a 
                # hosted environment, but here we just need to detect 
                # if the turn is finished.

        # If Claude didn't use a tool in this turn, we are done
        if not has_tool_use:
            break
            
        # If there was a tool use, in a real agent loop you'd 
        # execute the tool and append 'tool_result'. 
        # For this demo, most skills will provide the final text 
        # in the same or next block.
        break 

    return "--- Test Complete ---"

if __name__ == "__main__":
    # Example paths
    BASE_DIR = Path(__file__).parent
    
    # --- 1. Pirate Skill (Instruction-only) ---
    pirate_path = BASE_DIR / "custom_skills" / "pirate-translator"
    pirate_skill = get_or_create_skill(pirate_path, "Pirate Translator")
    print(pirate_skill)
    print("\nTesting Pirate Skill...")
    pirate_result = test_skill(pirate_skill.id, "Tell the manager the meeting is moved to Friday.")
    print(pirate_result)

    print("-" * 30)

    # --- 2. Unit Converter Skill (With Scripts) ---
    unit_path = BASE_DIR / "custom_skills" / "unit-converter"
    unit_skill = get_or_create_skill(unit_path, "Scientific Unit Converter")
    print(unit_skill)
    print("\nTesting Unit Converter...")
    unit_result = test_skill(unit_skill.id, "How many smoots are in 12 furlongs?")
    print(unit_result)

import os

from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_ollama import ChatOllama

SAVE_DIR = os.path.dirname(os.path.abspath(__file__))


@tool
def save_text_file(filename: str, content: str) -> str:
    """Save the given text content to a .txt file in the agent's working folder."""
    path = os.path.join(SAVE_DIR, filename)
    with open(path, "w") as f:
        f.write(content)
    return f"Saved to {path}"


llm = ChatOllama(model="gemma4:12b", temperature=0)

# Create an agent using the LLM, giving it the file-saving tool
agent = create_agent(llm, tools=[save_text_file])

# Define the task for the agent
task = "Write a short poem about the beauty of nature, then save it to poem.txt."

# Execute the task with the agent, logging each step as it runs
for step in agent.stream({"messages": [{"role": "user", "content": task}]}, stream_mode="updates"):
    for node_name, node_output in step.items():
        print(f"--- step: {node_name} ---")
        for message in node_output["messages"]:
            message.pretty_print()


'''
One of the outputs I got:
Golden light paints the waking hill,
Where morning mist hangs deep and still.
The forest breathes in shades of pine,
Where tangled roots and vines entwine.

A river hums a liquid song,
O’er mossy stones that sit so long.
In every bloom and leaf of green,
A masterpiece is softly seen.
'''

'''
Result from temp 1.3:
Gold light spills o’er the waking peak,
Where ancient pines and whispers speak.
A ribbon of river weaves through the grass,
As seasons spin and shadows pass.

In every petal, a secret told,
In every leaf, a world unfold.
From mountain high to the forest deep,
The earth awakes while the valleys sleep.
'''


'''
Result from temp 0.0:
Gold light spills o'er mountain crests,
Where morning wakes in painted veils.
The forest breathes in emerald depths,
As every leaf and blossom sails.

A river carves a silver line,
Through ancient stones and mossy ground.
In every petal’s soft design,
A silent symphony is found.
'''
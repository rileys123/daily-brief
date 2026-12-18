from dotenv import load_dotenv
import os
import anthropic

load_dotenv() # load key from .env
client = anthropic.Anthropic() # picks up the API key automatically


# print(os.getenv("ANTHROPIC_API_KEY") is not None)

title = "Interest rates held at 4% in knife-edge vote but February rise possible"
summary = "The decision to hold was a surprise, as many analysts had predicted a rate rise to try to curb rising prices."

content = f"Title: {title}\nSummary: {summary}"

msg = client.messages.create(
    model="claude-haiku-5-5",
    max_tokens=300,
    thinking={"type": "disabled"},
    system="You are a financial news assistant. Summarize in two sentences, keep it concise, specific, and focus on the most important information; no filler. Use only the text provided. Do not add any names, numbers, or facts that are not in the text.",
    messages=[{"role": "user", "content": content}]
)
# print(msg.content[0].text)
# print(msg.usage)

'''
for block in msg.content: # msg.content is the list of blocks returned by the model
    print(block.type) # thinking or text
    if block.type == "text":
        print(block.text)
'''

text = "".join(block.text for block in msg.content if block.type == "text")
print(text)
print(msg.stop_reason)
print(msg.usage)
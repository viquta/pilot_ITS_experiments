from langchain_ollama import ChatOllama

llm = ChatOllama(model="gemma4:12b")
print(llm.invoke("Say hello in one sentence.").content)




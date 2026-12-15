import ollama
from datetime import datetime


with open("prompt/spec.md", "r", encoding="utf-8") as file:
    prompt = file.read()

with open("prompt/pesquisa.md", "r", encoding="utf-8") as file:
    prompt_pesquisa = file.read()
data_atual = datetime.now().astimezone().date().isoformat()
messages = [
    {
        "role": "system",
        "content": f"{prompt}\n\nData atual do sistema: {data_atual}.",
    }
]

conteudo_usuario = "quem ganhou nas eleições?"
messages.append({"role": "user", "content": conteudo_usuario})
messages.append({"role": "system", "content": prompt_pesquisa})

response = ollama.chat(
            model="qwen3:4b",
            messages=messages,
        )

print(response.message.content)
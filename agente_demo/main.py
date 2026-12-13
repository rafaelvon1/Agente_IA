import json
from json import tool
import re
import unicodedata
from datetime import datetime

import ollama
from ddgs import DDGS
from ddgs.exceptions import DDGSException


def somar(a, b):
    return a + b


def subtrair(a, b):
    return a - b


PALAVRAS_IGNORADAS = {
    "a", "as", "ao", "aos", "aconteceu", "de", "das", "do", "dos",
    "e", "em", "foi", "foram", "o", "os", "na", "nas", "no", "nos",
    "que", "qual", "quais", "quem", "participou", "participaram",
    "um", "uma",
}


def simplificar_consulta(consulta):
    texto = unicodedata.normalize("NFKD", consulta)
    texto = texto.encode("ascii", "ignore").decode("ascii").lower()
    palavras = re.findall(r"[a-z0-9]+", texto)
    return " ".join(palavra for palavra in palavras if palavra not in PALAVRAS_IGNORADAS)


def buscar_na_web(consulta):
    try:
        resultados = DDGS(timeout=10).text(
            consulta,
            region="br-pt",
            max_results=5,
            backend="google",
        )
    except DDGSException:
        consulta_simplificada = simplificar_consulta(consulta)
        if not consulta_simplificada or consulta_simplificada == consulta:
            raise
        resultados = DDGS(timeout=10).text(
            consulta_simplificada,
            region="br-pt",
            max_results=5,
            backend="google",
        )

    return json.dumps(
        [
            {
                "titulo": resultado.get("title", ""),
                "url": resultado.get("href", ""),
                "resumo": resultado.get("body", ""),
            }
            for resultado in resultados
            if resultado.get("href", "").startswith(("http://", "https://"))
        ],
        ensure_ascii=False,
    )


tools = [
    {
        "type": "function",
        "function": {
            "name": "somar",
            "description": "Soma dois números",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number", "description": "O primeiro número"},
                    "b": {"type": "number", "description": "O segundo número"},
                },
                "required": ["a", "b"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "subtrair",
            "description": "Subtrai dois números",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number", "description": "O primeiro número"},
                    "b": {"type": "number", "description": "O segundo número"},
                },
                "required": ["a", "b"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "buscar_na_web",
            "description": "Pesquisa na internet informações atuais ou que precisam de fontes",
            "parameters": {
                "type": "object",
                "properties": {
                    "consulta": {
                        "type": "string",
                        "description": "O que pesquisar na internet",
                    },
                },
                "required": ["consulta"],
            },
        },
    },
]

with open("prompt/spec.md", "r", encoding="utf-8") as file:
    prompt = file.read()

data_atual = datetime.now().astimezone().date().isoformat()
messages = [
    {
        "role": "system",
        "content": f"{prompt}\n\nData atual do sistema: {data_atual}.",
    }
]
funcoes = {
    "somar": somar,
    "subtrair": subtrair,
    "buscar_na_web": buscar_na_web,
}


def precisa_busca_na_web(pergunta):
    texto = unicodedata.normalize("NFKD", pergunta)
    texto = texto.encode("ascii", "ignore").decode("ascii").lower()
    termos_temporais = (
        "hoje",
        "agora",
        "atual",
        "recente",
        "noticia",
        "eleicao",
        "copa do mundo",
        "cotacao",
        "preco",
        "resultado",
        "candidato",
    )
    return bool(re.search(r"\b(?:19|20)\d{2}\b", texto)) or any(
        termo in texto for termo in termos_temporais
    )


def executar_agente(pergunta):
    conteudo = pergunta
    messages.append({"role": "user", "content": conteudo})

    for _ in range(5):
        response = ollama.chat(
            model="qwen3:4b",
            messages=messages,
            tools=tools,
        )
        print(f"resposta do agente ppp2: {response.message.tool_calls}")
        messages.append(response.message)
        if not response.message.tool_calls:
            return response.message.content
        for tool_call in response.message.tool_calls:
            nome = tool_call.function.name
            argumentos = tool_call.function.arguments
            funcao = funcoes.get(nome)
            if nome == "buscar_na_web":
                try:
                    resultados = buscar_na_web(pergunta)
                    funcao = funcoes.get(nome)
                    resultado = funcao(**argumentos)
                    messages.append(
                        {
                            "role": "tool",
                            "tool_name": nome,
                            "content": str(resultado),
                        }
                    )
                except DDGSException:
                    resposta = "Não consegui confirmar essa informação: a busca na internet não retornou resultados utilizáveis."
                    messages.extend(
                        [
                            {"role": "user", "content": pergunta},
                            {"role": "assistant", "content": resposta},
                        ]
                    )
                    return resposta

                print("Ferramenta executada: buscar_na_web")
                conteudo = (
                    f"{pergunta}\n\n"
                    "Resultados atuais da busca na web (JSON). Baseie os fatos atuais somente "
                    "nesses resultados, cite os URLs e informe se eles não forem suficientes:\n"
                    f"{resultados}"
                )
            if nome == "somar" or nome == "subtrair":
                if funcao is None:
                    raise ValueError(f"Ferramenta desconhecida solicitada pelo modelo: {nome}")

                resultado = funcao(**argumentos)
                print(f"Ferramenta executada: {nome}")
                messages.append(
                    {
                        "role": "tool",
                        "tool_name": nome,
                        "content": str(resultado),
                    }
                )
    raise RuntimeError("O agente excedeu o limite de chamadas de ferramentas.")

    #messages.append({"role": "user", "content": conteudo})

    # for _ in range(5):
    #     response = ollama.chat(
    #         model="qwen3:4b",
    #         messages=messages,
    #         tools=tools,
    #     )
    #     print(f"resposta do agente ppp2: {response.message.tool_calls}")
    #     messages.append(response.message)

    #     if not response.message.tool_calls:
    #         return response.message.content

    #     for tool_call in response.message.tool_calls:
    #         nome = tool_call.function.name
    #         argumentos = tool_call.function.arguments
    #         funcao = funcoes.get(nome)
    #         if funcao is None:
    #             raise ValueError(f"Ferramenta desconhecida solicitada pelo modelo: {nome}")

    #         resultado = funcao(**argumentos)
    #         print(f"Ferramenta executada: {nome}")
    #         messages.append(
    #             {
    #                 "role": "tool",
    #                 "tool_name": nome,
    #                 "content": str(resultado),
    #             }
    #         )

    # raise RuntimeError("O agente excedeu o limite de chamadas de ferramentas.")


def main():
    while True:
        pergunta = input("Digite sua pergunta (ou 'sair' para encerrar):\n")

        if pergunta.lower() == "sair":
            break
        resposta = executar_agente(pergunta)
        print(f"Resposta do agente: {resposta}")


if __name__ == "__main__":
    main()
import unicodedata
import re 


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

resultado = precisa_busca_na_web("hoje é um dia bom")

print(resultado)  # Saída: True
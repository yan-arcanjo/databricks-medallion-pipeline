"""Padronização de nomes de colunas."""
import re
import unicodedata


def to_snake_case(name):
    # Tira acentos: Preço -> Preco
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    # Separa maiúsculas: transactionID -> transaction_ID, HTTPCode -> HTTP_Code
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    # Qualquer outro caractere vira _
    return re.sub(r"[^a-zA-Z0-9]+", "_", name).strip("_").lower()

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


PRODUCTS = pd.DataFrame([
    ["Cuenta Ahorro Plus", "ahorro cuenta liquidez bajo riesgo", "ahorro", "bajo"],
    ["Tarjeta Cashback", "tarjeta compras cashback recompensas", "tarjeta", "medio"],
    ["Crédito Vehicular", "credito vehículo auto plazo financiamiento", "credito", "medio"],
    ["Inversión Crecimiento", "inversion fondos rendimiento largo plazo", "inversion", "alto"],
    ["Seguro Protección", "seguro protección familia salud cobertura", "seguro", "bajo"],
    ["Cuenta Nómina", "cuenta salario transferencias banca digital", "cuenta", "bajo"],
], columns=["product", "description", "category", "risk"])


def recommend(preferences: str, history=None, top_k=3):
    history = history or []
    corpus = PRODUCTS["description"].tolist() + [preferences]
    tfidf = TfidfVectorizer().fit_transform(corpus)
    content_scores = cosine_similarity(tfidf[-1], tfidf[:-1]).ravel()
    # Acceso explícito a la columna: `PRODUCTS.product` puede resolverse
    # como el método DataFrame.product en algunas versiones de pandas.
    collaborative = np.array([.20 if p in history else 0 for p in PRODUCTS["product"]])
    scores = .75 * content_scores + .25 * collaborative
    result = PRODUCTS.copy()
    result["score"] = scores
    return result.sort_values("score", ascending=False).head(top_k).reset_index(drop=True)

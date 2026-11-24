import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px

from src.data import ensure_data
from src.expert import combine_risk
from src.model import train_model, robustness
from src.recommender import recommend
import torch

st.set_page_config(page_title="FinGuard AI", page_icon="🛡️", layout="wide")
st.title("🛡️ FinGuard AI")
st.caption("Sistema experto de fraude bancario + recomendador híbrido de productos financieros")

@st.cache_resource
def load_system():
    df = ensure_data()
    model, scaler, metrics, test = train_model(df)
    return df, model, scaler, metrics, test

df, model, scaler, metrics, test = load_system()
tabs = st.tabs(["Detección en tiempo real", "Rendimiento y robustez", "Recomendador híbrido", "Datos"])

with tabs[0]:
    st.subheader("Evaluar una transacción")
    c1, c2, c3 = st.columns(3)
    amount = c1.number_input("Monto (USD)", 1.0, 25000.0, 850.0)
    hour = c2.slider("Hora", 0, 23, 14)
    distance = c3.number_input("Distancia desde operación anterior (km)", 0.0, 500.0, 12.0)
    c4, c5, c6 = st.columns(3)
    merchant = c4.slider("Riesgo del comercio", 0.0, 1.0, .25)
    velocity = c5.number_input("Transacciones en 1 hora", 0, 30, 2)
    failed = c6.number_input("Intentos fallidos", 0, 10, 0)
    if st.button("Analizar transacción", type="primary"):
        row = pd.Series(dict(amount=amount, hour=hour, distance_km=distance, merchant_risk=merchant, velocity_1h=velocity, failed_attempts=failed))
        values = scaler.transform(row.values.reshape(1, -1)).astype("float32")
        with torch.no_grad(): probability = torch.sigmoid(model(torch.tensor(values).unsqueeze(1))).item()
        result = combine_risk(probability, row)
        st.metric("Riesgo final", f"{result['risk']:.1%}", result["level"])
        st.progress(result["risk"])
        if result["rules"]: st.warning("Reglas activadas: " + ", ".join(result["rules"]))
        else: st.success("No se activaron reglas expertas.")

with tabs[1]:
    st.subheader("Métricas del modelo CNN")
    cols = st.columns(6)
    for col, (key, value) in zip(cols, metrics.items()): col.metric(key.upper(), f"{value:.3f}")
    robust = robustness(model, scaler, test[0], test[1], noise=.20)
    st.write("Robustez ante ruido gaussiano (σ = 0.20)")
    st.dataframe(pd.DataFrame([metrics, robust], index=["original", "perturbado"]), use_container_width=True)
    chart = px.histogram(pd.DataFrame({"probabilidad": test[2], "clase": np.where(test[1] == 1, "fraude", "normal")}), x="probabilidad", color="clase", nbins=30)
    st.plotly_chart(chart, use_container_width=True)

with tabs[2]:
    st.subheader("Productos recomendados")
    preferences = st.text_input("Describe tus necesidades", "quiero ahorrar y proteger a mi familia")
    history = st.multiselect("Productos usados anteriormente", ["Cuenta Ahorro Plus", "Tarjeta Cashback", "Crédito Vehicular", "Inversión Crecimiento", "Seguro Protección", "Cuenta Nómina"])
    result = recommend(preferences, history)
    st.dataframe(result[["product", "category", "risk", "score"]], use_container_width=True)
    st.info("La puntuación combina 75% similitud de contenido y 25% señal colaborativa del historial.")

with tabs[3]:
    st.subheader("Resumen del conjunto sintético")
    st.write(f"Registros: {len(df):,} | Tasa de fraude: {df.fraud.mean():.1%}")
    st.plotly_chart(px.scatter(df.sample(min(1500, len(df)), random_state=1), x="amount", y="distance_km", color=df.sample(min(1500, len(df)), random_state=1).fraud.astype(str), log_x=True, labels={"color": "fraude"}), use_container_width=True)

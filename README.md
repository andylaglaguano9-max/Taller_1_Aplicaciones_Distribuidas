# FinGuard AI

Sistema experto académico para **detección de fraude bancario** y **recomendación personalizada de productos financieros**.

## Componentes

- CNN 1D para aprender patrones locales en secuencias de transacciones.
- Representación 3D de cada evento: `monto`, `distancia` y `riesgo horario`.
- Capa experta con reglas explicables y combinación de probabilidad + reglas.
- Evaluación de robustez con ruido gaussiano y perturbaciones de monto.
- Recomendador híbrido: contenido + filtrado colaborativo basado en similitud.
- Dashboard interactivo en Streamlit.

## Instalación

```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Ejecución

```bash
streamlit run app.py
```

La aplicación genera datos sintéticos reproducibles en `data/` y entrena/guarda el modelo en `artifacts/` al iniciarse.

## Entrenamiento desde consola

```bash
python scripts/train.py
```

## Nota académica

Los datos son sintéticos y no representan clientes reales. En un entorno productivo se deben agregar anonimización, monitoreo de deriva, validación humana, calibración y controles de cumplimiento normativo.

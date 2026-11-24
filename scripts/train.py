from src.data import ensure_data
from src.model import train_model, save_bundle

df = ensure_data()
model, scaler, metrics, _ = train_model(df, epochs=18)
save_bundle(model, scaler)
print("Modelo entrenado")
for key, value in metrics.items():
    print(f"{key}: {value:.4f}")
